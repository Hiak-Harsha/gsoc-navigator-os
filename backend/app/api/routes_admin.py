import time
from collections import deque
from datetime import datetime, timezone
from typing import Deque, Dict, Any

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.auth import require_admin
from app.config import settings
from app.database import backup_sqlite_db, get_db, list_sqlite_backups, restore_sqlite_backup
from app.models.contribution import Contribution
from app.models.issue import CoachingSession
from app.models.monitoring import Notification, Task
from app.models.proposal import Proposal
from app.models.user import User
from app.services.llm_service import llm_service
from app.services.pr_monitor import pr_monitor
from app.services.strategy_service import strategy_service

router = APIRouter(prefix="/admin", tags=["Admin Diagnostics"])

# In-memory ring buffer for recent backend / worker issues visible only to Admin
_recent_system_events: Deque[Dict[str, Any]] = deque(maxlen=50)


def record_system_event(level: str, source: str, message: str) -> None:
    _recent_system_events.appendleft({
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "level": level,
        "source": source,
        "message": message,
    })


@router.get("/overview")
async def get_admin_overview(
    db: Session = Depends(get_db),
    admin_user: User = Depends(require_admin),
):
    users = db.query(User).order_by(User.created_at.desc()).all()
    ai_health = await llm_service.check_health()

    user_summaries = []
    for u in users:
        pr_count = db.query(Contribution).filter(Contribution.user_id == u.id).count()
        proposal_count = db.query(Proposal).filter(Proposal.user_id == u.id).count()
        coaching_count = db.query(CoachingSession).filter(CoachingSession.user_id == u.id).count()
        user_summaries.append({
            "id": u.id,
            "name": u.name,
            "email": u.email,
            "github_username": u.github_username,
            "university": u.university,
            "is_admin": u.is_admin,
            "overall_readiness_score": u.overall_readiness_score,
            "current_stage": u.current_stage,
            "pr_count": pr_count,
            "proposal_count": proposal_count,
            "coaching_count": coaching_count,
            "has_github_token": bool(u.github_token),
            "last_login_at": u.last_login_at.isoformat() if u.last_login_at else None,
            "last_github_sync_at": u.last_github_sync_at.isoformat() if u.last_github_sync_at else None,
            "created_at": u.created_at.isoformat() if u.created_at else None,
        })

    return {
        "admin": {
            "id": admin_user.id,
            "name": admin_user.name,
            "email": admin_user.email,
        },
        "system": {
            "environment": settings.ENVIRONMENT,
            "database_backend": "sqlite (WAL)" if settings.DATABASE_URL.startswith("sqlite") else "postgresql",
            "github_server_token_configured": bool(settings.GITHUB_TOKEN),
            "monitoring_interval_seconds": settings.MONITORING_INTERVAL_SECONDS,
            "ai_health": ai_health,
        },
        "totals": {
            "users": len(users),
            "contributions": db.query(Contribution).count(),
            "proposals": db.query(Proposal).count(),
            "coaching_sessions": db.query(CoachingSession).count(),
            "tasks": db.query(Task).count(),
            "notifications": db.query(Notification).count(),
        },
        "users": user_summaries,
        "backups": list_sqlite_backups(),
        "recent_events": list(_recent_system_events),
    }


@router.post("/backup-db")
def admin_backup_db(admin_user: User = Depends(require_admin)):
    path = backup_sqlite_db(reason="admin")
    if not path:
        return {"status": "skipped", "message": "Backups are only local-file based for SQLite; PostgreSQL uses managed snapshots."}
    record_system_event("INFO", "admin_backup", f"Database backup created by {admin_user.email}: {path}")
    return {"status": "ok", "backup_path": path, "backups": list_sqlite_backups()}


@router.post("/rollback-db")
def admin_rollback_db(filename: str, admin_user: User = Depends(require_admin)):
    ok = restore_sqlite_backup(filename)
    if not ok:
        raise HTTPException(status_code=404, detail="Backup file not found or rollback not supported on this database engine.")
    record_system_event("WARNING", "admin_rollback", f"Database rolled back to {filename} by {admin_user.email}")
    return {"status": "restored", "filename": filename}


@router.post("/sync-user/{user_id}")
def admin_sync_user_github(
    user_id: int,
    db: Session = Depends(get_db),
    admin_user: User = Depends(require_admin),
):
    target_user = db.query(User).filter(User.id == user_id).first()
    if not target_user:
        raise HTTPException(status_code=404, detail="User not found")
    res = pr_monitor.sync_user_github_prs(db, target_user)
    analytics = strategy_service.recalculate_user_analytics(db, target_user)
    record_system_event("INFO", "admin_sync", f"Admin {admin_user.email} synced GitHub PRs for {target_user.email}: {res}")
    return {**res, "analytics": analytics}


@router.get("/users/{user_id}")
def admin_get_user_details(
    user_id: int,
    db: Session = Depends(get_db),
    admin_user: User = Depends(require_admin),
):
    u = db.query(User).filter(User.id == user_id).first()
    if not u:
        raise HTTPException(status_code=404, detail="User not found")
    analytics = strategy_service.recalculate_user_analytics(db, u)
    contribs = db.query(Contribution).filter(Contribution.user_id == u.id).order_by(Contribution.created_at.desc()).all()
    proposals = db.query(Proposal).filter(Proposal.user_id == u.id).all()
    tasks = db.query(Task).filter(Task.user_id == u.id).all()
    return {
        "user": {
            "id": u.id,
            "name": u.name,
            "email": u.email,
            "github_username": u.github_username,
            "university": u.university,
            "graduation_year": u.graduation_year,
            "is_admin": u.is_admin,
            "onboarding_completed": u.onboarding_completed,
            "preferred_languages": u.preferred_languages,
            "target_domains": u.target_domains,
            "gsoc_goal": u.gsoc_goal,
            "weekly_hours": u.weekly_hours,
            "experience_level": u.experience_level,
            "overall_readiness_score": u.overall_readiness_score,
            "current_stage": u.current_stage,
            "last_login_at": u.last_login_at.isoformat() if u.last_login_at else None,
            "last_github_sync_at": u.last_github_sync_at.isoformat() if u.last_github_sync_at else None,
        },
        "analytics": analytics,
        "skills": [{"name": s.name, "level": s.estimated_level, "evidence": s.verified_evidence} for s in u.skills],
        "contributions": [{"id": c.id, "title": c.pr_title, "status": c.status, "url": c.pr_url} for c in contribs],
        "proposals": [{"id": p.id, "title": p.title, "status": p.status, "score": p.review_score} for p in proposals],
        "tasks": [{"id": t.id, "title": t.title, "status": t.status, "priority": t.priority} for t in tasks],
    }


@router.post("/users/{user_id}/recalculate")
def admin_recalculate_user(
    user_id: int,
    db: Session = Depends(get_db),
    admin_user: User = Depends(require_admin),
):
    u = db.query(User).filter(User.id == user_id).first()
    if not u:
        raise HTTPException(status_code=404, detail="User not found")
    analytics = strategy_service.recalculate_user_analytics(db, u)
    record_system_event("INFO", "admin_analytics", f"Admin {admin_user.email} recalculated analytics for {u.email}")
    return {"status": "ok", "user_id": u.id, "analytics": analytics}


@router.post("/test-ai")
async def admin_test_ai(admin_user: User = Depends(require_admin)):
    start = time.perf_counter()
    text, source = await llm_service.analyze_with_meta(
        "Respond with a concise 1-sentence readiness check for GSoC Navigator OS.",
        system_prompt="You are a system health check assistant.",
    )
    elapsed_ms = round((time.perf_counter() - start) * 1000, 1)
    return {
        "status": "ok",
        "source": source,
        "latency_ms": elapsed_ms,
        "sample_output": text[:300],
    }
