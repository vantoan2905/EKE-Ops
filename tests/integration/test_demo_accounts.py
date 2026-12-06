"""Exercise demo sessions against an explicitly configured PostgreSQL test database."""

import os
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text

from eke_ops.api.app import app
from eke_ops.core.config import settings
from eke_ops.infrastructure.auth import accounts


@pytest.fixture
def client(monkeypatch):
    database_url = os.getenv("EKE_TEST_DATABASE_URL")
    if not database_url:
        pytest.skip("set EKE_TEST_DATABASE_URL to a migrated test database")
    engine = create_engine(database_url)
    monkeypatch.setattr(accounts, "engine", engine)
    monkeypatch.setattr(settings, "enable_demo_auth", True)
    with TestClient(app) as test_client:
        yield test_client, engine
    engine.dispose()


def test_registration_login_and_revocation(client):
    api, engine = client
    email = f"test-{uuid4()}@example.com"
    password = "demo-password"
    try:
        response = api.post("/auth/register", json={"email": email.upper(), "password": password, "display_name": "Test"})
        assert response.status_code == 201
        assert response.json()["email"] == email
        assert api.post("/auth/register", json={"email": email, "password": password, "display_name": "Test"}).status_code == 409
        assert api.post("/auth/login", json={"email": email, "password": "wrong-password"}).status_code == 401
        assert api.post("/auth/login", json={"email": "unknown@example.com", "password": password}).status_code == 401
        response = api.post("/auth/login", json={"email": email, "password": password})
        assert response.status_code == 200
        token = response.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}
        assert api.get("/auth/me", headers=headers).json()["email"] == email
        with engine.connect() as connection:
            stored = connection.execute(text("SELECT password_hash FROM eke_demo.demo_accounts WHERE email = :email"), {"email": email}).scalar_one()
            assert password not in stored
            assert connection.execute(text("SELECT count(*) FROM eke_demo.demo_sessions WHERE token_hash = :token"), {"token": token}).scalar_one() == 0
        assert api.post("/auth/logout", headers=headers).status_code == 204
        assert api.get("/auth/me", headers=headers).status_code == 401
    finally:
        with engine.begin() as connection:
            connection.execute(text("DELETE FROM eke_demo.demo_accounts WHERE email = :email"), {"email": email})


def test_demo_auth_can_be_disabled(client, monkeypatch):
    api, _ = client
    monkeypatch.setattr(settings, "enable_demo_auth", False)
    assert api.post("/auth/login", json={"email": "test@example.com", "password": "demo-password"}).status_code == 503
