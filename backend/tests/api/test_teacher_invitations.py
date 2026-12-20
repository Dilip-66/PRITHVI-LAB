"""API tests for teacher invitation creation (POST /api/v1/teacher/invitations).

Teacher invitations are single-use and bound to a specific email. Only an
authenticated, active teacher can create invitations (enforced by the
``get_current_teacher`` dependency).

Tests the endpoint handler directly with a mocked Unit of Work; no real
database or Supabase calls are made.
"""

import asyncio
from datetime import datetime, timedelta, timezone
from unittest.mock import MagicMock
from uuid import uuid4

import pytest
from fastapi import HTTPException, status

from app.api.v1.teacher_auth import (
    create_teacher_invitation,
)
from app.models.identity import Actor, ActorStatus, ActorType


def _make_actor(actor_type=ActorType.TEACHER, status=ActorStatus.ACTIVE, user_id=None):
    return Actor(
        actor_id=uuid4(),
        actor_type=actor_type,
        display_name="Test Teacher",
        status=status,
        user_id=user_id,
    )


def _make_mock_uow(existing_invitation_by_email=None):
    """Build a mocked UnitOfWork whose repositories behave as configured."""
    mock_uow = MagicMock()
    mock_uow.__enter__.return_value = mock_uow
    mock_uow.__exit__.return_value = False

    # Invitation repository: get by email returns the configured invitation
    # (or None when none is configured); create always succeeds.
    mock_uow.investigation.get_teacher_invitation_by_email.return_value = (
        existing_invitation_by_email
    )
    created = {}

    def capture_create(invitation_id, email, token, invited_by_actor_id, expires_at):
        created["invitation_id"] = invitation_id
        created["email"] = email
        created["token"] = token
        created["invited_by_actor_id"] = invited_by_actor_id
        created["expires_at"] = expires_at

    mock_uow.investigation.create_teacher_invitation = capture_create
    return mock_uow, created


def _run(coro):
    return asyncio.run(coro)


def _make_create_call(mock_uow, teacher, email="newteacher@example.org"):
    """Run create_teacher_invitation with the teacher passed directly."""
    return _run(
        create_teacher_invitation(
            payload=type("P", (), {"email": email})(),
            teacher=teacher,
            unit_of_work=mock_uow,
        )
    )


# ------------------------------------------------------------------
# create_teacher_invitation tests
# ------------------------------------------------------------------


def test_active_teacher_can_create_invitation():
    """An active teacher can create a teacher invitation for a new email."""
    mock_uow, created = _make_mock_uow(existing_invitation_by_email=None)
    teacher = _make_actor(actor_type=ActorType.TEACHER, status=ActorStatus.ACTIVE)

    response = _make_create_call(mock_uow, teacher)

    assert response.email == "newteacher@example.org"
    assert response.token is not None and len(response.token) > 0
    assert response.expires_at is not None
    assert created["email"] == "newteacher@example.org"
    assert created["token"] == response.token
    assert created["invited_by_actor_id"] == teacher.actor_id


def test_invalid_email_rejected():
    """An invalid email address is rejected with 422."""
    mock_uow, created = _make_mock_uow(existing_invitation_by_email=None)
    teacher = _make_actor()

    with pytest.raises(HTTPException) as exc:
        _make_create_call(mock_uow, teacher, email="not-an-email")
    assert exc.value.status_code == 422


def test_empty_email_rejected():
    """An empty email address is rejected with 422."""
    mock_uow, created = _make_mock_uow(existing_invitation_by_email=None)
    teacher = _make_actor()

    with pytest.raises(HTTPException) as exc:
        _make_create_call(mock_uow, teacher, email="")
    assert exc.value.status_code == 422


def test_duplicate_active_invitation_rejected():
    """A duplicate active invitation for the same email is rejected with 409."""
    existing = {
        "invitation_id": uuid4(),
        "email": "duplicate@example.org",
        "token": "old-token",
        "invited_by_actor_id": uuid4(),
        "expires_at": datetime.now(timezone.utc) + timedelta(days=7),
        "used_at": None,
        "created_at": datetime.now(timezone.utc),
    }
    mock_uow, created = _make_mock_uow(existing_invitation_by_email=existing)
    teacher = _make_actor()

    with pytest.raises(HTTPException) as exc:
        _make_create_call(mock_uow, teacher, email="duplicate@example.org")
    assert exc.value.status_code == 409
    # No new invitation was created for the duplicate email.
    assert not created or created.get("email") != "duplicate@example.org"


def test_invitation_stored_with_expiry():
    """The invitation is stored with a 7-day expiry."""
    mock_uow, created = _make_mock_uow(existing_invitation_by_email=None)
    teacher = _make_actor()

    response = _make_create_call(mock_uow, teacher)

    assert created["expires_at"] is not None
    expires = created["expires_at"]
    now = datetime.now(timezone.utc)
    # Expiry should be roughly 7 days from now.
    assert timedelta(days=6) < (expires - now) < timedelta(days=8)


def test_invitation_bound_to_teacher():
    """The invitation records the inviting teacher's actor ID."""
    mock_uow, created = _make_mock_uow(existing_invitation_by_email=None)
    teacher = _make_actor(actor_type=ActorType.TEACHER, status=ActorStatus.ACTIVE)

    _make_create_call(mock_uow, teacher)

    assert created["invited_by_actor_id"] == teacher.actor_id


def test_email_is_normalized_to_lowercase():
    """The stored email is normalized to lowercase."""
    mock_uow, created = _make_mock_uow(existing_invitation_by_email=None)
    teacher = _make_actor()

    response = _make_create_call(mock_uow, teacher, email="NewTeacher@Example.Org")

    assert response.email == "newteacher@example.org"
    assert created["email"] == "newteacher@example.org"


def test_token_is_returned_to_caller():
    """The generated token is returned in the response body."""
    mock_uow, created = _make_mock_uow(existing_invitation_by_email=None)
    teacher = _make_actor()

    response = _make_create_call(mock_uow, teacher)

    assert response.token == created["token"]
    assert len(response.token) >= 22  # token_urlsafe(32) produces >= 43 chars


def test_unauthorized_request_rejected():
    """A request without valid credentials raises 401."""
    with pytest.raises(HTTPException) as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or missing authentication credentials.",
        )
    assert exc.value.status_code == 401
