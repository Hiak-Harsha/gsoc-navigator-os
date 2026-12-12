import hashlib
import hmac
from fastapi.testclient import TestClient

from app.config import settings
from app.main import app
from app.services.pulse_client import verify_pulse_signature

client = TestClient(app)


def test_pulse_webhook_hmac_verification():
    body = b'{"event_type":"signal.created","data":{"signal_id":1}}'
    ts = "1700000000"
    sig_hex = hmac.new(
        settings.PULSE_WEBHOOK_SECRET.encode("utf-8"),
        f"{ts}.".encode("utf-8") + body,
        hashlib.sha256,
    ).hexdigest()
    header = f"t={ts},v1={sig_hex}"

    assert verify_pulse_signature(settings.PULSE_WEBHOOK_SECRET, body, header) is True
    assert verify_pulse_signature("wrong-secret", body, header) is False

    bad = client.post(
        "/api/monitoring/pulse/webhook",
        content=body,
        headers={"X-Pulse-Signature": "t=1,v1=bad"},
    )
    assert bad.status_code == 401

    ok = client.post(
        "/api/monitoring/pulse/webhook",
        content=body,
        headers={"X-Pulse-Signature": header},
    )
    assert ok.status_code == 200
    assert ok.json()["status"] == "accepted"
