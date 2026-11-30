from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session
from typing import List, Dict, Any, Optional
from datetime import datetime, timezone
from app.database import get_db
from app.models.user import User
from app.models.monitoring import Task, Notification
from app.models.organization import Organization, UserOrganizationPreference
from app.models.contribution import Contribution
from app.models.proposal import Proposal
from app.schemas.monitoring import TaskOut
from app.auth import get_current_user
from app.services.pr_monitor import pr_monitor
from app.services.strategy_service import strategy_service
from app.api.routes_orgs import seed_organizations_if_empty

router = APIRouter(prefix="/dashboard", tags=["Execution Command Center"])


class AIChatRequest(BaseModel):
    question: str
    history: Optional[List[Dict[str, str]]] = None


def seed_default_tasks_if_empty(db: Session, user: User):
    if db.query(Task).filter(Task.user_id == user.id).count() == 0:
        tasks = [
            Task(
                user_id=user.id,
                title="Fork and clone SymPy repository locally",
                description="Set up python virtual environment, run `pip install -e .`, and execute unit tests.",
                priority="high",
                reason="Hands-on environment setup is Stage 1 requirement.",
                estimated_hours=1.5,
                status="pending",
                completion_criteria="`pytest sympy/core` runs green without errors.",
            ),
            Task(
                user_id=user.id,
                title="Investigate issue #24891 (Rational Exponent Zero Division)",
                description="Follow the 8-step coaching workflow to isolate the root cause.",
                priority="critical",
                reason="Identified as top 'Start Now' match for your profile.",
                estimated_hours=3.0,
                status="pending",
                completion_criteria="Reproduce bug with minimal 3-line script.",
            ),
            Task(
                user_id=user.id,
                title="Draft Weekly Timeline for Matrix Exp GSoC Proposal",
                description="Incorporate feedback from Proposal Studio audit (add buffer week).",
                priority="medium",
                reason="Proposals with buffer weeks score 15% higher in mentor reviews.",
                estimated_hours=2.0,
                status="pending",
                completion_criteria="Proposal audit score passes 80%.",
            ),
        ]
        db.add_all(tasks)
        db.commit()


@router.get("/overview")
def get_dashboard_overview(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    user = current_user
    seed_organizations_if_empty(db, user)
    seed_default_tasks_if_empty(db, user)

    # Auto-sync user's GitHub PRs if github_username is set and never synced (or stale > 15 min)
    if user.github_username:
        last_sync = user.last_github_sync_at
        if last_sync and last_sync.tzinfo is None:
            last_sync = last_sync.replace(tzinfo=timezone.utc)
        if last_sync is None or (datetime.now(timezone.utc) - last_sync).total_seconds() > 900:
            try:
                pr_monitor.sync_user_github_prs(db, user)
            except Exception:
                pass

    shortlisted_orgs = (
        db.query(UserOrganizationPreference)
        .filter(UserOrganizationPreference.user_id == user.id, UserOrganizationPreference.is_shortlisted == True)
        .count()
    )
    analytics = strategy_service.recalculate_user_analytics(db, user)
    total_contributions = db.query(Contribution).filter(Contribution.user_id == user.id).count()
    proposals_count = db.query(Proposal).filter(Proposal.user_id == user.id).count()
    unread_notifications = (
        db.query(Notification)
        .filter(Notification.user_id == user.id, Notification.is_read == False)
        .count()
    )
    pending_tasks = (
        db.query(Task).filter(Task.user_id == user.id, Task.status == "pending").count()
    )

    return {
        "user": {
            "name": user.name,
            "stage": analytics["stage"],
            "readiness_score": analytics["readiness_score"],
            "university": user.university,
            "grad_year": user.graduation_year,
        },
        "stats": {
            "shortlisted_orgs": shortlisted_orgs,
            "total_contributions": total_contributions,
            "merged_prs": analytics["merged_prs"],
            "open_prs": analytics["open_prs"],
            "proposals_drafted": proposals_count,
            "unread_notifications": unread_notifications,
            "pending_tasks": pending_tasks,
            "completed_tasks": analytics["completed_tasks"],
        },
        "system_status": {
            "monitoring_active": True,
            "sources_tracked": 3,
            "current_target_year": 2027,
        },
    }


@router.get("/briefing")
def get_daily_briefing(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return strategy_service.generate_daily_briefing(db, current_user)


@router.get("/weekly-review")
def get_weekly_review(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return strategy_service.generate_weekly_review(db, current_user)


@router.get("/context-snapshot")
def get_context_snapshot(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return strategy_service.build_portfolio_snapshot(db, current_user)


@router.get("/ai-suggestions")
async def get_ai_suggestions(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return await strategy_service.generate_ai_suggestions(db, current_user)


@router.post("/ai-chat")
async def post_ai_chat(
    payload: AIChatRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if not payload.question.strip():
        raise HTTPException(status_code=400, detail="Question cannot be empty")
    return await strategy_service.ask_copilot(db, current_user, payload.question.strip(), payload.history)


@router.get("/tasks", response_model=List[TaskOut])
def list_tasks(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    seed_default_tasks_if_empty(db, current_user)
    return (
        db.query(Task)
        .filter(Task.user_id == current_user.id)
        .order_by(Task.created_at.desc())
        .all()
    )


@router.post("/tasks/{task_id}/status")
def update_task_status(
    task_id: int,
    status: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    task = db.query(Task).filter(Task.id == task_id, Task.user_id == current_user.id).first()
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    task.status = status
    task.updated_at = datetime.now(timezone.utc)
    db.commit()
    strategy_service.recalculate_user_analytics(db, current_user)
    return {"status": "success", "task_id": task.id, "new_status": task.status}
