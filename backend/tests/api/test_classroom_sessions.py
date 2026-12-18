"""API tests for classroom session creation."""

from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from unittest.mock import MagicMock
from uuid import uuid4

import pytest
from fastapi import FastAPI, Request
from fastapi.testclient import TestClient

from app.api.dependencies import get_current_actor, get_unit_of_work
from app.api.v1.classrooms import router
from app.models.identity import Actor, ActorType
from app.services.idempotency import IdempotencyKey, IdempotencyRecord


@pytest.fixture
def teacher():
    return Actor(
        actor_id=uuid4(),
        actor_type=ActorType.TEACHER,
        display_name="API Teacher",
    )


@pytest.fixture
def api_setup(monkeypatch, teacher):
    """Override dependencies so tests don't contact Supabase or a real DB."""
    import app.services.classroom_session_application as classroom_service

    settings = SimpleNamespace(
        JOIN_CODE_PEPPER="test-only-secret-pepper",
        SUPABASE_URL="https://example.supabase.co",
        SUPABASE_KEY="test-key",
    )
    monkeypatch.setattr(
        classroom_service, "get_settings", lambda: settings
    )

    mock_uow = MagicMock()
    mock_uow.__enter__.return_value = mock_uow
    mock_uow.__exit__.return_value = False
    mock_uow.idempotency.add_if_absent.return_value = True
    mock_uow.sessions.get_by_join_code_digest.return_value = None
    mock_uow.sessions.save = MagicMock()
    mock_uow.sessions.add_membership = MagicMock()

    def override_uow(request: Request):
        yield mock_uow

    def override_actor():
        return teacher

    app = FastAPI()
    app.include_router(router, prefix="/classrooms")
    app.dependency_overrides[get_unit_of_work] = override_uow
    app.dependency_overrides[get_current_actor] = override_actor

    client = TestClient(app)
    return client, mock_uow


def test_create_session_returns_201(api_setup):
    client, mock_uow = api_setup

    response = client.post(
        "/classrooms/sessions",
        headers={
            "Authorization": "Bearer fake-token",
            "Idempotency-Key": "classroom-test-001",
            "Content-Type": "application/json",
        },
        json={"duration_minutes": 240},
    )

    assert response.status_code == 201
    body = response.json()
    assert body["join_code_available"] is True
    assert body["join_code"] is not None
    assert len(body["join_code"]) == 6
    assert body["status"] == "active"
    assert "session_id" in body
    assert "owner_actor_id" in body


def test_retry_same_key_returns_200_without_join_code(api_setup, teacher):
    client, mock_uow = api_setup

    # First request
    response1 = client.post(
        "/classrooms/sessions",
        headers={
            "Authorization": "Bearer fake-token",
            "Idempotency-Key": "classroom-test-002",
            "Content-Type": "application/json",
        },
        json={"duration_minutes": 240},
    )
    assert response1.status_code == 201
    assert response1.json()["join_code_available"] is True

    # Second request with same key - add_if_absent returns False
    def add_if_absent_false(record):
        return False

    mock_uow.idempotency.add_if_absent = add_if_absent_false
    session_id = uuid4()
    owner_actor_id = uuid4()
    now = datetime.now(timezone.utc)
    expires_at = now + timedelta(minutes=240)
    result_reference = (
        '{"session_id": "%s", "owner_actor_id": "%s", '
        '"created_at": "%s", "expires_at": "%s", "status": "active"}'
        % (session_id, owner_actor_id, now.isoformat(), expires_at.isoformat())
    )
    existing_record = IdempotencyRecord(
        idempotency_key=IdempotencyKey(
            actor_id=teacher.actor_id,
            operation="create_classroom_session",
            key="classroom-test-002",
        ),
        request_fingerprint="classroom-test-002",
        result_reference=result_reference,
    )
    mock_uow.idempotency.get_by_key.return_value = existing_record

    response2 = client.post(
        "/classrooms/sessions",
        headers={
            "Authorization": "Bearer fake-token",
            "Idempotency-Key": "classroom-test-002",
            "Content-Type": "application/json",
        },
        json={"duration_minutes": 240},
    )

    assert response2.status_code == 200
    assert response2.json()["join_code_available"] is False
    assert response2.json()["join_code"] is None
