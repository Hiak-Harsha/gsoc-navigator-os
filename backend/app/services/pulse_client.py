"""API-first client for consuming OpenSource Pulse intelligence."""

import hashlib
import hmac
from typing import Any, Optional

import httpx
from sqlalchemy.orm import Session

from app.config import settings
from app.models.monitoring import Notification
from app.models.user import User


def verify_pulse_signature(secret: str, raw_body: bytes, header: str) -> bool:
    """Verify X-Pulse-Signature: t=<ts>,v1=<hex> header."""
    try:
        parts = dict(item.split("=", 1) for item in header.split(","))
        ts = parts["t"]
        expected_v1 = hmac.new(
            secret.encode("utf-8"),
            f"{ts}.".encode("utf-8") + raw_body,
            hashlib.sha256,
        ).hexdigest()
        return hmac.compare_digest(expected_v1, parts["v1"])
    except Exception:
        return False


def _pulse_headers() -> dict[str, str]:
    headers = {"Accept": "application/json"}
    if settings.PULSE_API_KEY:
        headers["X-API-Key"] = settings.PULSE_API_KEY
    return headers


async def fetch_pulse_signals(
    *,
    min_urgency: str = "medium",
    limit: int = 20,
) -> dict[str, Any]:
    """Fetch prioritized signals from OpenSource Pulse with graceful degradation."""
    url = f"{settings.PULSE_BASE_URL.rstrip('/')}/signals"
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            resp = await client.get(
                url,
                params={"min_urgency": min_urgency, "limit": limit},
                headers=_pulse_headers(),
            )
            resp.raise_for_status()
            return resp.json()
    except Exception as exc:
        return {"items": [], "next_cursor": None, "total_matching": 0, "error": str(exc)}


async def fetch_pulse_opportunities(
    *,
    skills: Optional[list[str]] = None,
    limit: int = 20,
) -> list[dict[str, Any]]:
    """Fetch ranked opportunities from OpenSource Pulse, optionally matched to user skills."""
    url = f"{settings.PULSE_BASE_URL.rstrip('/')}/opportunities"
    params: dict[str, Any] = {"limit": limit}
    if skills:
        params["skills"] = ",".join(skills)
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            resp = await client.get(url, params=params, headers=_pulse_headers())
            resp.raise_for_status()
            data = resp.json()
            return data if isinstance(data, list) else []
    except Exception:
        return []


async def sync_pulse_signals_for_user(db: Session, user: User) -> int:
    """Import high-priority Pulse signals into Navigator notifications without duplicates."""
    data = await fetch_pulse_signals(min_urgency="high", limit=20)
    created = 0
    for sig in data.get("items") or []:
        source_url = sig.get("source_url")
        title = f"[Pulse] {sig.get('title', 'Community Signal')}"[:500]
        exists = (
            db.query(Notification)
            .filter(
                Notification.user_id == user.id,
                Notification.source_url == source_url,
                Notification.title == title,
            )
            .first()
        )
        if exists:
            continue
        bullets = sig.get("summary_bullets") or []
        summary = " ".join(bullets) if bullets else sig.get("next_action", "")
        db.add(
            Notification(
                user_id=user.id,
                priority=sig.get("urgency", "medium"),
                category=sig.get("primary_category", "general"),
                title=title,
                summary=summary or title,
                source_url=source_url,
                personal_impact=f"Source: {sig.get('organization_name') or sig.get('organization_id')} ({sig.get('processing_mode')})",
                action_required=sig.get("next_action"),
                channel="pulse_api",
            )
        )
        created += 1
    if created:
        db.commit()
    return created
