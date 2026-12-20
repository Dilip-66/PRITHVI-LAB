"""Endpoint tests for POST /api/v1/student/auth/sync.

Covers the auth gate (missing / invalid bearer token) against the real
application, plus the get-or-create identity flow where a real Supabase
access token is available. The create / retrieve / idempotent tests are
skipped gracefully when a Supabase sign-up token cannot be obtained
(e.g. during auth rate-limiting) rather than fabricating an identity.
"""

import os
from uuid import UUID, uuid4

import httpx
import pytest
from dotenv import load_dotenv
from fastapi.testclient import TestClient

from app.core.config import get_settings
from app.main import app


@pytest.fixture()
def client():
    with TestClient(app) as test_client:
        yield test_client


def test_sync_missing_token_is_rejected(client):
    response = client.post("/api/v1/student/auth/sync", json={})
    assert response.status_code == 401
    assert "WWW-Authenticate" in response.headers


def test_sync_invalid_token_is_rejected(client):
    response = client.post(
        "/api/v1/student/auth/sync",
        json={"display_name": "Nope"},
        headers={"Authorization": "Bearer definitely-not-a-real-supabase-token"},
    )
    assert response.status_code == 401


def _supabase_access_token():
    """Best-effort: sign up a real Supabase user and return its access token.

    Returns None when Supabase signup is unavailable or rate-limited, so the
    caller can skip instead of fabricating an identity.
    """
    load_dotenv(".env")
    url = get_settings().SUPABASE_URL
    key = get_settings().SUPABASE_KEY
    if not url or not key:
        return None
    from supabase import create_client

    sb = create_client(url, key)
    email = f"sync.integ.{uuid4().hex[:10]}@gmail.com"
    try:
        result = sb.auth.sign_up({"email": email, "password": "TestPass123!"})
        session = result.session
        return session.access_token if session else None
    except Exception:
        return None


def _supabase_user_id(token: str):
    load_dotenv(".env")
    settings = get_settings()
    response = httpx.get(
        f"{settings.SUPABASE_URL.rstrip('/')}/auth/v1/user",
        headers={"apikey": settings.SUPABASE_KEY, "Authorization": f"Bearer {token}"},
    )
    response.raise_for_status()
    return response.json()["id"]


@pytest.mark.skipif(
    os.environ.get("CI") == "true",
    reason="Supabase signup may be rate-limited in CI.",
)
def test_sync_creates_and_retrieves_student_identity(client):
    token = _supabase_access_token()
    if token is None:
        pytest.skip("Could not obtain a Supabase access token.")

    # First sync: no actor linked to this Supabase user -> creates one.
    response = client.post(
        "/api/v1/student/auth/sync",
        json={"display_name": "Integration Student"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["is_new"] is True
    assert body["actor_type"] == "student"
    assert isinstance(body["display_name"], str) and body["display_name"]
    actor_id = body["actor_id"]

    # Second sync: same Supabase identity -> retrieves the existing record.
    response = client.post(
        "/api/v1/student/auth/sync",
        json={"display_name": "Integration Student"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["is_new"] is False
    assert body["actor_id"] == actor_id
    assert body["actor_type"] == "student"


@pytest.mark.skipif(
    os.environ.get("CI") == "true",
    reason="Supabase signup may be rate-limited in CI.",
)
def test_sync_rejects_non_student_identity(client):
    token = _supabase_access_token()
    if token is None:
        pytest.skip("Could not obtain a Supabase access token.")

    user_id = _supabase_user_id(token)

    # Pre-link the Supabase user to a teacher-typed actor directly in the DB.
    from app.core.database import Database
    from app.models.identity import Actor, ActorStatus, ActorType
    from app.repositories.postgres import PostgresActorRepository

    settings = get_settings()
    db = Database(settings.DATABASE_URL)
    db.open()
    try:
        with db.connection() as connection:
            repo = PostgresActorRepository(connection)
            teacher = Actor(
                actor_id=uuid4(),
                actor_type=ActorType.TEACHER,
                display_name="Teacher Linked to Supabase",
                status=ActorStatus.ACTIVE,
                user_id=UUID(user_id),
            )
            repo.save(teacher)
    finally:
        db.close()

    response = client.post(
        "/api/v1/student/auth/sync",
        json={"display_name": "Integration Student"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 403, response.text
