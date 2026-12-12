from fastapi import APIRouter, Depends, Header, HTTPException, Request
from sqlalchemy.orm import Session
from typing import List, Optional
from app.auth import get_current_user
from app.config import settings
from app.database import get_db
from app.models.monitoring import MonitoredSource, Notification, SourceVersion
from app.models.user import Skill, User
from app.schemas.monitoring import MonitoredSourceOut, NotificationOut, SourceVersionOut
from app.services.monitoring_service import monitoring_service
from app.services.pulse_client import (
    fetch_pulse_opportunities,
    fetch_pulse_signals,
    sync_pulse_signals_for_user,
    verify_pulse_signature,
)

router = APIRouter(prefix="/monitoring", tags=["Monitoring & Notifications"])

@router.get("/sources", response_model=List[MonitoredSourceOut])
def list_sources(db: Session = Depends(get_db)):
    monitoring_service.seed_default_sources(db)
    return db.query(MonitoredSource).all()

@router.post("/check")
async def trigger_check(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    monitoring_service.seed_default_sources(db)
    sources = db.query(MonitoredSource).all()
    notifications_created = 0
    for s in sources:
        notif = await monitoring_service.check_source(s, db, current_user)
        if notif:
            notifications_created += 1
    return {
        "status": "success",
        "sources_checked": len(sources),
        "notifications_generated": notifications_created
    }

@router.get("/notifications", response_model=List[NotificationOut])
def list_notifications(
    unread_only: bool = False,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    query = db.query(Notification).filter(Notification.user_id == current_user.id)
    if unread_only:
        query = query.filter(Notification.is_read == False)
    return query.order_by(Notification.created_at.desc()).all()

@router.put("/notifications/read-all")
def mark_all_read(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    updated = (
        db.query(Notification)
        .filter(Notification.user_id == current_user.id, Notification.is_read == False)
        .update({"is_read": True}, synchronize_session=False)
    )
    db.commit()
    return {"status": "success", "marked_read": updated}


@router.put("/notifications/{notification_id}/read")
def mark_read(
    notification_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    notif = (
        db.query(Notification)
        .filter(Notification.id == notification_id, Notification.user_id == current_user.id)
        .first()
    )
    if not notif:
        raise HTTPException(status_code=404, detail="Notification not found")
    notif.is_read = True
    db.commit()
    return {"status": "success", "id": notif.id}


@router.get("/pulse/signals")
async def get_pulse_signals(
    min_urgency: str = "medium",
    limit: int = 20,
    current_user: User = Depends(get_current_user),
):
    """Fetch prioritized signals from OpenSource Pulse."""
    return await fetch_pulse_signals(min_urgency=min_urgency, limit=limit)


@router.get("/pulse/opportunities")
async def get_pulse_opportunities(
    limit: int = 20,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Fetch skill-matched opportunities from OpenSource Pulse using the user's Navigator skills."""
    user_skills = [
        s.name
        for s in db.query(Skill).filter(Skill.user_id == current_user.id).all()
    ]
    return await fetch_pulse_opportunities(skills=user_skills or None, limit=limit)


@router.post("/pulse/sync")
async def sync_from_pulse(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Pull high-priority signals from OpenSource Pulse into Navigator notifications."""
    created = await sync_pulse_signals_for_user(db, current_user)
    return {"status": "success", "notifications_created": created}


@router.post("/pulse/webhook")
async def receive_pulse_webhook(
    request: Request,
    x_pulse_signature: Optional[str] = Header(default=None),
):
    """Receive HMAC-signed webhook deliveries from OpenSource Pulse."""
    raw_body = await request.body()
    if not x_pulse_signature or not verify_pulse_signature(
        settings.PULSE_WEBHOOK_SECRET, raw_body, x_pulse_signature
    ):
        raise HTTPException(status_code=401, detail="Invalid Pulse webhook signature")
    payload = await request.json()
    return {"status": "accepted", "event_type": payload.get("event_type")}
