"""API tests for teacher account provisioning (POST /api/v1/teacher/auth/sync).

Teacher provisioning is invitation-only. On first sign-in the sync endpoint
requires a valid, unused, unexpired invitation whose email matches the
authenticated Supabase account before creating a teacher actor. The actor
type is assigned server-side and is never accepted from the client.

Tests the endpoint handler directly with a mocked Unit of Work and a mocked
Supabase profile lookup; no real Supabase or database calls are made.
"""

import asyncio
from datetime import datetime, timedelta, timezone
from unittest.mock import MagicMock, patch
from uuid import UUID, uuid4

import pytest
from fastapi import HTTPException

from app.api.v1.teacher_auth import (
    list_teacher_invitations,
    sync_teacher_account,
)
from app.models.identity import Actor, ActorStatus, ActorType

VALID_EMAIL = "teacher@example.org"


def _make_actor(actor_type=ActorType.TEACHER, status=ActorStatus.ACTIVE, user_id=None):
    return Actor(
        actor_id=uuid4(),
        actor_type=actor_type,
        display_name="Test Actor",
        status=status,
        user_id=user_id,
    )


def _make_invitation(email=VALID_EMAIL, token="valid-invitation-token"):
    return {
        "invitation_id": uuid4(),
        "email": email,
        "token": token,
        "invited_by_actor_id": None,
        "expires_at": datetime.now(timezone.utc) + timedelta(days=7),
        "used_at": None,
        "created_at": datetime.now(timezone.utc),
    }


def _make_mock_uow(existing_actor=None, invitation=None):
    """Build a mocked UnitOfWork whose actor repository behaves as configured."""
    mock_uow = MagicMock()
    mock_uow.__enter__.return_value = mock_uow
    mock_uow.__exit__.return_value = False
    mock_uow.actors.get_by_user_id.return_value = existing_actor

    # Invitation repository: get by token returns the configured invitation
    # (or None when none is configured); marking used always succeeds.
    mock_uow.investigation.get_teacher_invitation_by_token.return_value = invitation
    mock_uow.investigation.mark_teacher_invitation_used.return_value = True

    saved = []

    def capture_save(actor):
        saved.append(actor)

    mock_uow.actors.save = capture_save
    return mock_uow, saved


def _run(coro):
    return asyncio.run(coro)


def _make_creds():
    class FakeCreds:
        scheme = "bearer"
        credentials = "fake-token"

    return FakeCreds()


def _make_sync_call(mock_uow, display_name="Dr. Rao", invitation_token="valid-invitation-token"):
    """Run sync_teacher_account with resolution functions mocked to avoid
    real HTTP calls to Supabase and dev-token resolution."""
    import app.api.v1.teacher_auth as ta_module

    def fake_dev_actor(credentials, uow):
        return None

    async def fake_profile(credentials):
        return (uuid4(), VALID_EMAIL)

    with patch.object(
        ta_module, "_resolve_dev_actor", new=fake_dev_actor
    ), patch.object(
        ta_module, "_resolve_supabase_user_profile", new=fake_profile
    ):
        return _run(
            sync_teacher_account(
                payload=type(
                    "P",
                    (),
                    {"display_name": display_name, "invitation_token": invitation_token},
                )(),
                credentials=_make_creds(),
                unit_of_work=mock_uow,
            )
        )


# ------------------------------------------------------------------
# sync_teacher_account tests
# ------------------------------------------------------------------


def test_sync_uses_development_actor_without_supabase_lookup():
    """A valid development token resolves synchronously and stops there."""
    import app.api.v1.teacher_auth as ta_module

    dev_actor = _make_actor()
    mock_uow, saved = _make_mock_uow(existing_actor=None, invitation=None)
    fake_profile = MagicMock(
        side_effect=AssertionError("development auth must not call Supabase")
    )

    with patch.object(
        ta_module, "_resolve_dev_actor", return_value=dev_actor
    ) as resolve_dev, patch.object(
        ta_module, "_resolve_supabase_user_profile", new=fake_profile
    ):
        response = _run(
            sync_teacher_account(
                payload=type(
                    "P",
                    (),
                    {"display_name": None, "invitation_token": None},
                )(),
                credentials=_make_creds(),
                unit_of_work=mock_uow,
            )
        )

    resolve_dev.assert_called_once()
    fake_profile.assert_not_called()
    assert response.is_new is False
    assert response.actor_id == str(dev_actor.actor_id)
    assert response.actor_type == "teacher"
    assert saved == []


def test_sync_falls_back_to_supabase_when_dev_resolution_returns_none():
    """A non-matching dev token must use the verified Supabase profile path."""
    import app.api.v1.teacher_auth as ta_module

    mock_uow, saved = _make_mock_uow(
        existing_actor=None, invitation=_make_invitation()
    )
    user_id = uuid4()

    async def fake_profile(credentials):
        return user_id, VALID_EMAIL

    with patch.object(
        ta_module, "_resolve_dev_actor", return_value=None
    ) as resolve_dev, patch.object(
        ta_module,
        "_resolve_supabase_user_profile",
        new=MagicMock(side_effect=fake_profile),
    ) as resolve_supabase:
        response = _run(
            sync_teacher_account(
                payload=type(
                    "P",
                    (),
                    {
                        "display_name": "Supabase Teacher",
                        "invitation_token": "valid-invitation-token",
                    },
                )(),
                credentials=_make_creds(),
                unit_of_work=mock_uow,
            )
        )

    resolve_dev.assert_called_once()
    assert resolve_supabase.call_count == 1
    assert response.is_new is True
    assert response.actor_type == "teacher"
    assert saved[0].user_id == user_id
    assert isinstance(saved[0].user_id, UUID)


def test_sync_creates_teacher_actor_with_valid_invitation():
    """First sign-in creates a new teacher actor and consumes the invitation."""
    mock_uow, saved = _make_mock_uow(existing_actor=None, invitation=_make_invitation())

    response = _make_sync_call(mock_uow)

    assert response.is_new is True
    assert response.actor_type == "teacher"
    assert response.display_name == "Dr. Rao"
    assert len(saved) == 1
    assert saved[0].actor_type is ActorType.TEACHER
    assert saved[0].display_name == "Dr. Rao"
    assert saved[0].status is ActorStatus.ACTIVE
    assert saved[0].user_id is not None
    # The single-use invitation was consumed.
    mock_uow.investigation.mark_teacher_invitation_used.assert_called_once()


def test_sync_requires_invitation_token():
    """Creating a teacher actor without an invitation token is rejected (422)."""
    mock_uow, saved = _make_mock_uow(existing_actor=None, invitation=None)

    with pytest.raises(HTTPException) as exc:
        _make_sync_call(mock_uow, invitation_token=None)
    assert exc.value.status_code == 422
    # No actor created, no invitation touched.
    assert len(saved) == 0
    mock_uow.investigation.mark_teacher_invitation_used.assert_not_called()


def test_sync_rejects_invalid_invitation():
    """An unknown, used, or expired invitation token is rejected (404)."""
    mock_uow, saved = _make_mock_uow(existing_actor=None, invitation=None)

    with pytest.raises(HTTPException) as exc:
        _make_sync_call(mock_uow, invitation_token="does-not-exist")
    assert exc.value.status_code == 404
    assert len(saved) == 0
    mock_uow.investigation.mark_teacher_invitation_used.assert_not_called()


def test_sync_rejects_email_mismatch():
    """An invitation whose email differs from the Supabase account is rejected (403)."""
    mock_uow, saved = _make_mock_uow(
        existing_actor=None, invitation=_make_invitation(email="someone-else@example.org")
    )

    with pytest.raises(HTTPException) as exc:
        _make_sync_call(mock_uow)
    assert exc.value.status_code == 403
    assert len(saved) == 0
    mock_uow.investigation.mark_teacher_invitation_used.assert_not_called()


def test_sync_retrieves_existing_teacher_actor():
    """Subsequent sign-in returns the existing actor (no duplicate, no invitation needed)."""
    existing = _make_actor()
    mock_uow, saved = _make_mock_uow(existing_actor=existing, invitation=None)

    response = _make_sync_call(mock_uow)

    assert response.is_new is False
    assert response.actor_id == str(existing.actor_id)
    assert response.actor_type == "teacher"
    # save must NOT be called for an existing actor.
    assert len(saved) == 0


def test_sync_retrieves_existing_actor_using_uuid_subject():
    """A provider subject string is converted before repository lookup."""
    user_id = uuid4()
    existing = _make_actor(user_id=user_id)
    mock_uow, saved = _make_mock_uow(existing_actor=existing, invitation=None)

    async def fake_profile(credentials):
        return str(user_id), VALID_EMAIL

    import app.api.v1.teacher_auth as ta_module

    with patch.object(
        ta_module, "_resolve_dev_actor", return_value=None
    ), patch.object(
        ta_module, "_resolve_supabase_user_profile", new=fake_profile
    ):
        response = _run(
            sync_teacher_account(
                payload=type(
                    "P",
                    (),
                    {"display_name": None, "invitation_token": None},
                )(),
                credentials=_make_creds(),
                unit_of_work=mock_uow,
            )
        )

    mock_uow.actors.get_by_user_id.assert_called_once_with(user_id)
    assert response.is_new is False
    assert response.actor_id == str(existing.actor_id)
    assert saved == []


def test_sync_rejects_malformed_supabase_user_id_with_401():
    """A malformed provider subject never reaches the repository or writes."""
    mock_uow, saved = _make_mock_uow(
        existing_actor=None, invitation=_make_invitation()
    )

    async def fake_profile(credentials):
        return "not-a-uuid", VALID_EMAIL

    import app.api.v1.teacher_auth as ta_module

    with patch.object(
        ta_module, "_resolve_dev_actor", return_value=None
    ), patch.object(
        ta_module, "_resolve_supabase_user_profile", new=fake_profile
    ):
        with pytest.raises(HTTPException) as exc:
            _run(
                sync_teacher_account(
                    payload=type(
                        "P",
                        (),
                        {
                            "display_name": "Invalid Subject",
                            "invitation_token": "valid-invitation-token",
                        },
                    )(),
                    credentials=_make_creds(),
                    unit_of_work=mock_uow,
                )
            )

    assert exc.value.status_code == 401
    mock_uow.actors.get_by_user_id.assert_not_called()
    mock_uow.investigation.get_teacher_invitation_by_token.assert_not_called()
    assert saved == []


def test_sync_rejects_non_teacher_actor():
    """A Supabase-linked student actor cannot sync as a teacher."""
    student = _make_actor(actor_type=ActorType.STUDENT)
    mock_uow, saved = _make_mock_uow(existing_actor=student, invitation=None)

    with pytest.raises(HTTPException) as exc:
        _make_sync_call(mock_uow)
    assert exc.value.status_code == 403
    assert len(saved) == 0


def test_sync_rejects_inactive_teacher():
    """A suspended teacher actor cannot sync."""
    inactive = _make_actor(status=ActorStatus.SUSPENDED)
    mock_uow, saved = _make_mock_uow(existing_actor=inactive, invitation=None)

    with pytest.raises(HTTPException) as exc:
        _make_sync_call(mock_uow)
    assert exc.value.status_code == 403
    assert len(saved) == 0


def test_sync_actor_type_cannot_be_spoofed():
    """The actor type is always TEACHER regardless of client input."""
    mock_uow, saved = _make_mock_uow(existing_actor=None, invitation=_make_invitation())

    response = _make_sync_call(mock_uow)

    assert response.actor_type == "teacher"
    assert saved[0].actor_type is ActorType.TEACHER


def test_teacher_can_list_own_invitations_without_tokens():
    """Invitation listing is authorized and never returns token material."""
    teacher = _make_actor()
    mock_uow, _ = _make_mock_uow()
    created_at = datetime.now(timezone.utc)
    mock_uow.investigation.list_teacher_invitations.return_value = [
        {
            "invitation_id": uuid4(),
            "email": VALID_EMAIL,
            "expires_at": created_at + timedelta(days=7),
            "used_at": None,
            "created_at": created_at,
            "is_active": True,
        }
    ]

    response = _run(
        list_teacher_invitations(teacher=teacher, unit_of_work=mock_uow)
    )

    mock_uow.investigation.list_teacher_invitations.assert_called_once_with(
        teacher.actor_id
    )
    assert len(response) == 1
    assert response[0].email == VALID_EMAIL
    assert response[0].is_active is True
    assert not hasattr(response[0], "token")
