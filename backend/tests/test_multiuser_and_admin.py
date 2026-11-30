from fastapi.testclient import TestClient
from app.main import app
from app.config import settings
from tests.conftest import get_or_register_headers

client = TestClient(app)


def test_unauthenticated_requests_rejected():
    assert client.get("/api/profile").status_code == 401
    assert client.get("/api/dashboard/overview").status_code == 401
    assert client.get("/api/contributions").status_code == 401
    assert client.get("/api/proposals").status_code == 401
    assert client.get("/api/admin/overview").status_code == 401


def test_multiuser_isolation():
    h1 = get_or_register_headers(
        client,
        email="friend1@example.com",
        name="Friend One",
        github_username="friend-one",
        university="MIT",
    )
    h2 = get_or_register_headers(
        client,
        email="friend2@example.com",
        name="Friend Two",
        github_username="friend-two",
        university="Stanford",
    )

    p1 = client.get("/api/profile", headers=h1).json()
    p2 = client.get("/api/profile", headers=h2).json()
    assert p1["email"] == "friend1@example.com"
    assert p2["email"] == "friend2@example.com"
    assert p1["is_admin"] is False
    assert p2["is_admin"] is False

    # User 1 creates a private proposal; User 2 must not see or access it
    created = client.post(
        "/api/proposals",
        headers=h1,
        json={
            "organization_id": 1,
            "title": "Friend One Secret Proposal",
            "project_idea_title": "Secret Idea",
        },
    )
    assert created.status_code == 200
    prop_id = created.json()["id"]

    u2_list = client.get("/api/proposals", headers=h2).json()
    assert all(p["id"] != prop_id for p in u2_list)
    assert client.get(f"/api/proposals/{prop_id}", headers=h2).status_code == 404


def test_sole_admin_access_control():
    friend_headers = get_or_register_headers(
        client,
        email="regular.friend@example.com",
        name="Regular Friend",
        github_username="Hiak-Harsha",  # Spoofing GitHub handle must NOT grant admin!
    )
    assert client.get("/api/admin/overview", headers=friend_headers).status_code == 403
    assert client.post("/api/admin/test-ai", headers=friend_headers).status_code == 403

    admin_headers = get_or_register_headers(
        client,
        email=settings.ADMIN_EMAIL,
        name="Harsha (Admin)",
        github_username=settings.ADMIN_GITHUB_USERNAME,
    )
    overview = client.get("/api/admin/overview", headers=admin_headers)
    assert overview.status_code == 200
    data = overview.json()
    assert data["admin"]["email"] == settings.ADMIN_EMAIL
    assert data["totals"]["users"] >= 2

    ai_ping = client.post("/api/admin/test-ai", headers=admin_headers)
    assert ai_ping.status_code == 200
    assert ai_ping.json()["status"] == "ok"

    assert client.post("/api/admin/backup-db", headers=friend_headers).status_code == 403
    backup_res = client.post("/api/admin/backup-db", headers=admin_headers)
    assert backup_res.status_code == 200
    assert backup_res.json()["status"] in ("ok", "skipped")

    # Test admin sync-user endpoint does not crash (even when offline/mocked)
    users = overview.json()["users"]
    target_id = users[0]["id"]
    sync_res = client.post(f"/api/admin/sync-user/{target_id}", headers=admin_headers)
    assert sync_res.status_code == 200


def test_personalized_onboarding_and_org_isolation():
    h_py = get_or_register_headers(client, email="py.user@example.com", name="Py User")
    h_cpp = get_or_register_headers(client, email="cpp.user@example.com", name="Cpp User")

    r_py = client.post(
        "/api/profile/onboarding",
        headers=h_py,
        json={
            "preferred_languages": ["Python"],
            "target_domains": ["Mathematics & Scientific Computing"],
            "gsoc_goal": "Get selected for Google Summer of Code 2027",
            "weekly_hours": 15,
            "experience_level": "Intermediate",
        },
    )
    assert r_py.status_code == 200
    assert r_py.json()["onboarding_completed"] is True

    r_cpp = client.post(
        "/api/profile/onboarding",
        headers=h_cpp,
        json={
            "preferred_languages": ["C++"],
            "target_domains": ["Systems, Compilers & Tooling"],
            "gsoc_goal": "Make my first merged open-source PRs",
            "weekly_hours": 10,
            "experience_level": "Beginner",
        },
    )
    assert r_cpp.status_code == 200

    orgs_py = client.get("/api/organizations", headers=h_py).json()
    orgs_cpp = client.get("/api/organizations", headers=h_cpp).json()
    slugs_py = {o["slug"] for o in orgs_py}
    slugs_cpp = {o["slug"] for o in orgs_cpp}
    assert orgs_py[0]["slug"] != orgs_cpp[0]["slug"]
    assert slugs_py != slugs_cpp

    # Toggling shortlist for py.user must NOT affect cpp.user
    target_org_id = orgs_py[0]["id"]
    before_cpp = next((o["is_shortlisted"] for o in orgs_cpp if o["id"] == target_org_id), False)
    client.post(f"/api/organizations/{target_org_id}/shortlist", headers=h_py)
    after_cpp = next(
        (o["is_shortlisted"] for o in client.get("/api/organizations", headers=h_cpp).json() if o["id"] == target_org_id),
        False,
    )
    assert before_cpp == after_cpp


def test_real_email_validation_and_admin_user_details():
    bad_fmt = client.post(
        "/api/auth/register",
        json={"name": "Bad", "email": "not-an-email", "password": "password123"},
    )
    assert bad_fmt.status_code == 400

    disposable = client.post(
        "/api/auth/register",
        json={"name": "Fake", "email": "spam@mailinator.com", "password": "password123"},
    )
    assert disposable.status_code == 400

    admin_headers = get_or_register_headers(
        client,
        email=settings.ADMIN_EMAIL,
        name="Harsha (Admin)",
        github_username=settings.ADMIN_GITHUB_USERNAME,
    )
    overview = client.get("/api/admin/overview", headers=admin_headers).json()
    uid = overview["users"][0]["id"]
    details = client.get(f"/api/admin/users/{uid}", headers=admin_headers)
    assert details.status_code == 200
    assert "analytics" in details.json()
    recalc = client.post(f"/api/admin/users/{uid}/recalculate", headers=admin_headers)
    assert recalc.status_code == 200
    assert recalc.json()["status"] == "ok"
