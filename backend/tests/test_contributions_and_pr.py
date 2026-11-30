import pytest
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def test_contributions_tracking_and_pr_review(auth_headers):
    """Test F & G: Live Contribution tracking and PR quality review."""
    resp = client.get("/api/contributions", headers=auth_headers)
    assert resp.status_code == 200
    assert isinstance(resp.json(), list)

    # Automated PR code review
    audit_resp = client.post("/api/contributions/audit-pr", headers=auth_headers, json={
        "pr_number": 101,
        "repository_id": 1,
        "diff_or_code": "def test_rational_zero_exponent():\n    assert simplify(1/(x-x)) == S.ComplexInfinity"
    })
    assert audit_resp.status_code == 200
    audit_data = audit_resp.json()
    assert audit_data["score"] >= 80.0
    assert len(audit_data["strengths"]) > 0

    # Verify authenticated profile endpoint remains accessible
    profile_resp = client.get("/api/profile", headers=auth_headers)
    assert profile_resp.status_code == 200
