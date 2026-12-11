import json
import os
import re
import urllib.request
import urllib.error
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from typing import Dict, Any, List, Optional
from sqlalchemy.orm import Session
from app.models.contribution import Contribution
from app.models.organization import Repository
from app.models.monitoring import Notification


def get_github_token(user_token: Optional[str] = None) -> Optional[str]:
    if user_token and user_token.strip():
        return user_token.strip()
    return os.getenv("GITHUB_TOKEN") or os.getenv("GH_TOKEN")


def _create_dedup_notification(
    db: Session,
    user_id: int,
    priority: str,
    category: str,
    title: str,
    summary: str,
    source_url: Optional[str],
    action_required: str,
    personal_impact: str,
) -> Optional[Notification]:
    existing = (
        db.query(Notification)
        .filter(Notification.user_id == user_id, Notification.title == title)
        .first()
    )
    if existing:
        return None
    notif = Notification(
        user_id=user_id,
        priority=priority,
        category=category,
        title=title,
        summary=summary,
        source_url=source_url,
        action_required=action_required,
        personal_impact=personal_impact,
        is_read=False,
        channel="in_app",
        created_at=datetime.now(timezone.utc),
    )
    db.add(notif)
    return notif


class PRMonitorService:
    @staticmethod
    def _gh_get(url: str, token: Optional[str] = None) -> Optional[Dict[str, Any]]:
        headers = {
            "Accept": "application/vnd.github+json",
            "User-Agent": "GSoC-Navigator-Live-Monitor",
        }
        if token:
            headers["Authorization"] = f"Bearer {token}"
        req = urllib.request.Request(url, headers=headers)
        try:
            with urllib.request.urlopen(req, timeout=10) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except Exception:
            return None

    @staticmethod
    def get_pr_details(owner: str, repo: str, pr_number: int, token: Optional[str] = None) -> Dict[str, Any]:
        token = token or get_github_token()
        headers = {
            "Accept": "application/vnd.github+json",
            "User-Agent": "GSoC-Navigator-Live-Monitor",
        }
        if token:
            headers["Authorization"] = f"Bearer {token}"

        result: Dict[str, Any] = {
            "owner": owner,
            "repo": repo,
            "pr_number": pr_number,
            "state": "unknown",
            "is_merged": False,
            "merged_at": None,
            "mergeable_state": "unknown",
            "head_sha": None,
            "ci_total": 0,
            "ci_passed": 0,
            "ci_failed": 0,
            "ci_in_progress": 0,
            "failed_checks": [],
            "sympy_bot_status": "none",
            "human_responses": [],
            "alerts": [],
        }
        pr_author = ""

        pr_url = f"https://api.github.com/repos/{owner}/{repo}/pulls/{pr_number}"
        req = urllib.request.Request(pr_url, headers=headers)
        try:
            with urllib.request.urlopen(req, timeout=12) as resp:
                pr_data = json.loads(resp.read().decode("utf-8"))
                result["state"] = pr_data.get("state")
                result["is_merged"] = pr_data.get("merged", False)
                result["merged_at"] = pr_data.get("merged_at")
                result["mergeable_state"] = pr_data.get("mergeable_state")
                result["head_sha"] = pr_data.get("head", {}).get("sha")
                result["title"] = pr_data.get("title")
                result["html_url"] = pr_data.get("html_url")
                pr_author = (pr_data.get("user") or {}).get("login", "")
        except Exception as e:
            err_msg = str(e)
            if "403" in err_msg or "rate limit" in err_msg.lower():
                result["rate_limited"] = True
            else:
                result["alerts"].append(f"GitHub sync pending ({err_msg})")
            return result

        head_sha = result["head_sha"]
        if not head_sha:
            return result

        cr_url = f"https://api.github.com/repos/{owner}/{repo}/commits/{head_sha}/check-runs?per_page=100"
        req_cr = urllib.request.Request(cr_url, headers=headers)
        try:
            with urllib.request.urlopen(req_cr, timeout=12) as resp:
                cr_data = json.loads(resp.read().decode("utf-8"))
                runs = cr_data.get("check_runs", [])
                result["ci_total"] = cr_data.get("total_count", len(runs))
                for r in runs:
                    conclusion = r.get("conclusion")
                    status = r.get("status")
                    if conclusion in ("success", "skipped", "neutral"):
                        result["ci_passed"] += 1
                    elif conclusion in ("failure", "timed_out", "action_required"):
                        result["ci_failed"] += 1
                        result["failed_checks"].append(r.get("name"))
                    elif status in ("in_progress", "queued"):
                        result["ci_in_progress"] += 1
        except Exception as e:
            result["alerts"].append(f"Check runs fetch warning: {str(e)}")

        comments_url = f"https://api.github.com/repos/{owner}/{repo}/issues/{pr_number}/comments?per_page=100"
        req_c = urllib.request.Request(comments_url, headers=headers)
        try:
            with urllib.request.urlopen(req_c, timeout=12) as resp:
                comments = json.loads(resp.read().decode("utf-8"))
                for c in comments:
                    user_login = (c.get("user") or {}).get("login", "")
                    body = c.get("body", "")
                    if user_login == "sympy-bot":
                        if ":white_check_mark:" in body:
                            result["sympy_bot_status"] = "passed"
                        elif ":x:" in body or "issue with the AI disclosure" in body:
                            result["sympy_bot_status"] = "warning"
                            result["alerts"].append("sympy-bot requires AI Generation Disclosure adjustment.")
                    elif user_login == "pre-commit-ci[bot]":
                        if "pre-commit.ci - run passed" in body.lower():
                            result["alerts"].append("pre-commit.ci: All hooks passed.")
                    elif (
                        user_login
                        and not user_login.endswith("[bot]")
                        and user_login not in ("codecov", pr_author)
                    ):
                        result["human_responses"].append({
                            "id": c.get("id"),
                            "type": "comment",
                            "author": user_login,
                            "body": body.strip()[:280],
                            "created_at": c.get("created_at"),
                            "html_url": c.get("html_url"),
                        })
        except Exception:
            pass

        reviews_url = f"https://api.github.com/repos/{owner}/{repo}/pulls/{pr_number}/reviews?per_page=100"
        req_r = urllib.request.Request(reviews_url, headers=headers)
        try:
            with urllib.request.urlopen(req_r, timeout=12) as resp:
                reviews = json.loads(resp.read().decode("utf-8"))
                for r in reviews:
                    user_login = (r.get("user") or {}).get("login", "")
                    state = r.get("state", "")
                    rbody = (r.get("body") or "").strip()
                    if (
                        user_login
                        and not user_login.endswith("[bot]")
                        and user_login != pr_author
                        and (rbody or state in ("APPROVED", "CHANGES_REQUESTED"))
                    ):
                        result["human_responses"].append({
                            "id": r.get("id"),
                            "type": f"review:{state}",
                            "author": user_login,
                            "body": (rbody or f"Submitted PR review ({state})")[:280],
                            "created_at": r.get("submitted_at"),
                            "html_url": r.get("html_url"),
                        })
        except Exception:
            pass

        if result["human_responses"]:
            latest = result["human_responses"][-1]
            result["alerts"].append(
                f"💬 {len(result['human_responses'])} response(s) — latest from @{latest['author']}: {latest['body'][:90]}"
            )

        if result["is_merged"]:
            result["alerts"].append("🎉 CONGRATULATIONS! This pull request has been MERGED into upstream!")
        elif result["ci_failed"] > 0:
            result["alerts"].append(f"⚠️ {result['ci_failed']} check(s) failed: {', '.join(result['failed_checks'])}")
        elif result["ci_in_progress"] > 0:
            result["alerts"].append(f"⏳ {result['ci_in_progress']} CI checks currently running on commit {head_sha[:7]}.")
        elif result["ci_total"] > 0 and result["ci_passed"] == result["ci_total"]:
            result["alerts"].append("✅ All automated checks are GREEN and passing!")

        return result

    @classmethod
    def sync_user_github_prs(cls, db: Session, user: Any) -> Dict[str, Any]:
        """Dynamically fetch the given user's own GitHub Pull Requests by github_username."""
        username = (getattr(user, "github_username", None) or "").strip()
        if not username:
            return {"synced": 0, "skipped": True, "reason": "No github_username configured"}

        token = get_github_token(getattr(user, "github_token", None))
        url = f"https://api.github.com/search/issues?q=author:{username}+type:pr&sort=updated&order=desc&per_page=20"
        data = cls._gh_get(url, token)
        if not data or "items" not in data:
            return {"synced": 0, "skipped": False, "error": "GitHub API unavailable or rate-limited"}

        created = 0
        updated = 0
        now = datetime.now(timezone.utc)

        for item in data.get("items", []):
            pr_url = item.get("html_url", "")
            m = re.match(r"https://github\.com/([^/]+)/([^/]+)/pull/(\d+)", pr_url)
            if not m:
                continue
            owner, repo_name, pr_num_str = m.group(1), m.group(2), m.group(3)
            # Skip PRs opened on the user's own personal repositories (only track external/org PRs)
            if owner.lower() == username.lower():
                continue
            pr_num = int(pr_num_str)
            state = item.get("state", "open")
            is_merged = bool(item.get("pull_request", {}).get("merged_at"))
            norm_status = "merged" if is_merged else ("closed" if state == "closed" else "open")

            existing = (
                db.query(Contribution)
                .filter(Contribution.user_id == user.id, Contribution.pr_url == pr_url)
                .first()
            )
            if existing:
                existing.pr_title = item.get("title") or existing.pr_title
                existing.status = norm_status
                if is_merged and not existing.date_merged:
                    existing.date_merged = now
                updated += 1
            else:
                repo_obj = (
                    db.query(Repository)
                    .filter(Repository.full_name == f"{owner}/{repo_name}")
                    .first()
                )
                contrib = Contribution(
                    user_id=user.id,
                    repository_id=repo_obj.id if repo_obj else 1,
                    pr_number=pr_num,
                    pr_title=item.get("title") or f"{owner}/{repo_name} #{pr_num}",
                    pr_url=pr_url,
                    status=norm_status,
                    branch_name=f"pr-{pr_num}",
                    commits_count=1,
                    files_changed=json.dumps([]),
                    lines_added=0,
                    lines_deleted=0,
                    review_feedback_summary=f"Synced from GitHub ({owner}/{repo_name}#{pr_num})",
                    code_quality_assessment="Live GitHub PR",
                    demonstrated_skills=json.dumps([owner, repo_name]),
                    recurring_weaknesses_identified=json.dumps([]),
                    date_started=now,
                    date_merged=now if is_merged else None,
                    created_at=now,
                    updated_at=now,
                )
                db.add(contrib)
                created += 1

        user.last_github_sync_at = now
        db.commit()
        return {"synced": created + updated, "created": created, "updated": updated, "username": username}

    @classmethod
    def sync_all(cls, db: Session, token: Optional[str] = None, user_id: Optional[int] = None) -> List[Dict[str, Any]]:
        query = db.query(Contribution)
        if user_id is not None:
            query = query.filter(Contribution.user_id == user_id)
        contributions = query.all()
        synced_reports = []
        token = get_github_token(token)

        parsed_items = []
        for contrib in contributions:
            m = re.match(r"https://github\.com/([^/]+)/([^/]+)/pull/(\d+)", contrib.pr_url or "")
            if not m:
                continue
            parsed_items.append((contrib, m.group(1), m.group(2), int(m.group(3))))

        if parsed_items:
            with ThreadPoolExecutor(max_workers=min(8, len(parsed_items))) as pool:
                reports = list(
                    pool.map(
                        lambda item: cls.get_pr_details(item[1], item[2], item[3], token=token),
                        parsed_items,
                    )
                )
        else:
            reports = []

        for (contrib, owner, repo, pr_num), report in zip(parsed_items, reports):
            prev_status = contrib.status
            synced_reports.append(report)

            # Never overwrite existing PR status/summary if GitHub rate-limited or unreachable
            if report.get("state") == "unknown":
                continue

            short_sha = (report.get("head_sha") or "unknown")[:7]

            if report.get("is_merged"):
                contrib.status = "merged"
                if not contrib.date_merged:
                    contrib.date_merged = datetime.now(timezone.utc)
                _create_dedup_notification(
                    db=db,
                    user_id=contrib.user_id,
                    priority="critical",
                    category="pr_merged",
                    title=f"PR #{pr_num} Merged Upstream ({owner}/{repo})",
                    summary=f"{contrib.pr_title} has officially landed into {owner}/{repo}!",
                    source_url=contrib.pr_url,
                    action_required="Update your Proposal Studio prior-contributions links.",
                    personal_impact="Strong positive signal for your GSoC application.",
                )
            elif report.get("state") == "closed":
                contrib.status = "closed"
            elif report.get("ci_total", 0) > 0 and report.get("ci_passed", 0) == report.get("ci_total", 0):
                contrib.status = "approved"
                if prev_status != "approved":
                    _create_dedup_notification(
                        db=db,
                        user_id=contrib.user_id,
                        priority="medium",
                        category="ci_green",
                        title=f"All CI Green on {owner}/{repo} #{pr_num} ({short_sha})",
                        summary=f"All {report['ci_passed']} automated checks passed for commit {short_sha}.",
                        source_url=contrib.pr_url,
                        action_required="Ready for maintainer review; check for review comments.",
                        personal_impact="Clean CI increases review velocity.",
                    )
            else:
                contrib.status = "open"

            if report.get("ci_failed", 0) > 0:
                failed_list = ", ".join(report["failed_checks"][:5])
                _create_dedup_notification(
                    db=db,
                    user_id=contrib.user_id,
                    priority="high",
                    category="ci_failure",
                    title=f"CI Failure on {owner}/{repo} #{pr_num} ({short_sha})",
                    summary=f"{report['ci_failed']} check(s) failed: {failed_list}.",
                    source_url=contrib.pr_url,
                    action_required="Inspect failing check logs or ask Ollama Copilot for quick fix steps.",
                    personal_impact="Resolve CI errors promptly to keep PR reviewable.",
                )

            if report.get("sympy_bot_status") == "warning":
                _create_dedup_notification(
                    db=db,
                    user_id=contrib.user_id,
                    priority="high",
                    category="policy_warning",
                    title=f"Policy Notice from sympy-bot on PR #{pr_num}",
                    summary="sympy-bot flagged release notes or AI Generation Disclosure formatting.",
                    source_url=contrib.pr_url,
                    action_required="Edit PR description to satisfy SymPy release-notes and AI policy.",
                    personal_impact="Required gate before maintainer merge.",
                )

            for resp_item in report.get("human_responses", []):
                rtype = resp_item.get("type", "comment")
                author = resp_item.get("author", "maintainer")
                rid = resp_item.get("id")
                prio = "critical" if ("CHANGES_REQUESTED" in rtype or "APPROVED" in rtype) else "high"
                _create_dedup_notification(
                    db=db,
                    user_id=contrib.user_id,
                    priority=prio,
                    category="maintainer_response",
                    title=f"Response from @{author} on {owner}/{repo} #{pr_num} ({rtype} #{rid})",
                    summary=resp_item.get("body") or "New maintainer/contributor activity on your PR.",
                    source_url=resp_item.get("html_url") or contrib.pr_url,
                    action_required="Review the feedback and respond or push requested changes promptly.",
                    personal_impact="Maintainer engagement directly accelerates PR acceptance and GSoC visibility.",
                )

            ci_summary = f"CI: {report['ci_passed']}/{report['ci_total']} passing"
            if report["ci_failed"] > 0:
                ci_summary += f" ({report['ci_failed']} failing: {', '.join(report['failed_checks'])})"
            elif report["ci_in_progress"] > 0:
                ci_summary += f" ({report['ci_in_progress']} in progress)"
            contrib.review_feedback_summary = f"{ci_summary}. Latest alerts: {' | '.join(report['alerts'])}"

        db.commit()
        return synced_reports


pr_monitor = PRMonitorService()
