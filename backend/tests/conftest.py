import os
os.environ["DATABASE_URL"] = "sqlite:///./test_gsoc_navigator.db"

import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.database import Base, engine


def get_or_register_headers(
    client: TestClient,
    email: str = "tester@example.com",
    password: str = "testpass123",
    name: str = "Test Contributor",
    github_username: str = "octocat",
    university: str = "Test University",
    graduation_year: int = 2027,
):
    Base.metadata.create_all(bind=engine)
    resp = client.post(
        "/api/auth/register",
        json={
            "name": name,
            "email": email,
            "password": password,
            "github_username": github_username,
            "university": university,
            "graduation_year": graduation_year,
        },
    )
    if resp.status_code == 409:
        resp = client.post("/api/auth/login", json={"email": email, "password": password})
    assert resp.status_code in (200, 201), resp.text
    token = resp.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture(scope="session")
def auth_headers():
    client = TestClient(app)
    return get_or_register_headers(client)
