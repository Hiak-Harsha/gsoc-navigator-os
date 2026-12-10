from datetime import datetime, timezone
import os
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List
from app.auth import get_current_user
from app.database import get_db
from app.models.contribution import Contribution
from app.models.user import User
from app.schemas.contribution import ContributionOut, PRReviewRequest
from app.services.pr_intelligence import pr_intelligence
from app.services.pr_monitor import pr_monitor
from app.services.portfolio_seed import ensure_portfolio_seeded

router = APIRouter(prefix="/contributions", tags=["Contributions & PR Intelligence"])


@router.get("/live-status")
def get_live_status(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Fetch real-time GitHub status, CI checks, and bot reviews for the current user's PRs."""
    return pr_monitor.sync_all(db, token=current_user.github_token, user_id=current_user.id)


@router.post("/sync-live-status")
def sync_live_status(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Force sync database state with live GitHub checks and merges for the current user."""
    github_discovery = pr_monitor.sync_user_github_prs(db, current_user)
    reports = pr_monitor.sync_all(db, token=current_user.github_token, user_id=current_user.id)
    return {
        "status": "synchronized",
        "synced_count": len(reports),
        "github_discovery": github_discovery,
        "reports": reports,
    }


@router.post("/sync-github")
def sync_user_github_contributions(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Discover and sync the authenticated user's own GitHub PRs by github_username."""
    return pr_monitor.sync_user_github_prs(db, current_user)


@router.get("", response_model=List[ContributionOut])
def list_contributions(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if (current_user.github_username or "").lower() == "hiak-harsha":
        ensure_portfolio_seeded(db, current_user)
    if (
        (current_user.github_username or "").strip()
        and not os.getenv("PYTEST_CURRENT_TEST")
    ):
        last_sync = getattr(current_user, "last_github_sync_at", None)
        now = datetime.now(timezone.utc)
        if last_sync is not None and last_sync.tzinfo is None:
            last_sync = last_sync.replace(tzinfo=timezone.utc)
        if last_sync is None or (now - last_sync).total_seconds() >= 120:
            try:
                pr_monitor.sync_user_github_prs(db, current_user)
                pr_monitor.sync_all(db, token=current_user.github_token, user_id=current_user.id)
            except Exception:
                pass
    return (
        db.query(Contribution)
        .filter(Contribution.user_id == current_user.id)
        .order_by(Contribution.created_at.desc())
        .all()
    )


@router.post("/audit-pr")
def audit_pr(
    payload: PRReviewRequest,
    current_user: User = Depends(get_current_user),
):
    code = payload.diff_or_code or "def test_example(): assert True"
    return pr_intelligence.audit_pr_code(code, f"PR #{payload.pr_number}")


@router.post("/{contribution_id}/feedback")
def log_feedback(
    contribution_id: int,
    feedback_text: str,
    new_status: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    contrib = (
        db.query(Contribution)
        .filter(Contribution.id == contribution_id, Contribution.user_id == current_user.id)
        .first()
    )
    if not contrib:
        raise HTTPException(status_code=404, detail="Contribution not found")

    pr_intelligence.record_maintainer_feedback(contrib, current_user, feedback_text, new_status)
    db.commit()
    db.refresh(contrib)
    return {"status": "success", "contribution": contrib.pr_title, "new_status": contrib.status}
