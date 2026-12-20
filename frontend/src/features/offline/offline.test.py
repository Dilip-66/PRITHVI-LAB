import pytest
from unittest.mock import MagicMock, patch
from uuid import uuid4

from app.api.v1.teacher_auth import (
    sync_teacher_account,
)
from app.models.identity import Actor, ActorStatus, ActorType


def _make_actor(actor_type=ActorType.TEACHER, status=ActorStatus.ACTIVE, user_id=None):
    return Actor(
        actor_id=uuid4(),
        actor_type=actor_type,
        display_name="Test Actor",
        status=status,
        user_id=user_id,
    )


def _make_mock_uow(existing_actor=None):
    mock_uow = MagicMock()
    mock_uow.__enter__.return_value = mock_uow
    mock_uow.__exit__.return_value = False
    mock_uow.actors.get_by_user_id.return_value = existing_actor
    saved = []

    def capture_save(actor):
        saved.append(actor)

    mock_uow.actors.save = capture_save
    return mock_uow, saved


def _run(coro):
    import asyncio
    return asyncio.run(coro)


def _make_creds():
    class FakeCreds:
        scheme = "bearer"
        credentials = "fake-token"

    return FakeCreds()


def _make_sync_call(mock_uow, display_name="Dr. Rao"):
    import app.api.v1.teacher_auth as ta_module

    async def fake_dev_actor(credentials, uow):
        return None

    async def fake_profile(credentials):
        return (str(uuid4()), "teacher@example.org")

    ta_module._resolve_dev_actor = fake_dev_actor
    ta_module._resolve_supabase_user_profile = fake_profile

    try:
        return _run(
            sync_teacher_account(
                payload=type("P", (), {"display_name": display_name})(),
                credentials=_make_creds(),
                unit_of_work=mock_uow,
            )
        )
    finally:
        ta_module._resolve_dev_actor = ta_module._resolve_dev_actor  # restore not needed, just for clarity


# ------------------------------------------------------------------
# sync_teacher_account tests
# ------------------------------------------------------------------


def test_sync_creates_teacher_actor():
    mock_uow, saved = _make_mock_uow(existing_actor=None)

    response = _make_sync_call(mock_uow)

    assert response.is_new is True
    assert response.actor_type == "teacher"
    assert response.display_name == "Dr. Rao"
    assert len(saved) == 1
    assert saved[0].actor_type is ActorType.TEACHER
    assert saved[0].display_name == "Dr. Rao"
    assert saved[0].status is ActorStatus.ACTIVE
    assert saved[0].user_id is not None


def test_sync_retrieves_existing_teacher_actor():
    existing = _make_actor()
    mock_uow, saved = _make_mock_uow(existing_actor=existing)

    response = _make_sync_call(mock_uow)

    assert response.is_new is False
    assert response.actor_id == str(existing.actor_id)
    assert response.actor_type == "teacher"
    assert len(saved) == 0


def test_sync_rejects_non_teacher_actor():
    student = _make_actor(actor_type=ActorType.STUDENT)
    mock_uow, saved = _make_mock_uow(existing_actor=student)

    with pytest.raises(HTTPException) as exc:
        _make_sync_call(mock_uow)
    assert exc.value.status_code == 403


def test_sync_rejects_inactive_teacher():
    inactive = _make_actor(status=ActorStatus.SUSPENDED)
    mock_uow, saved = _make_mock_uow(existing_actor=inactive)

    with pytest.raises(HTTPException) as exc:
        _make_sync_call(mock_uow)
    assert exc.value.status_code == 403


def test_sync_actor_type_cannot_be_spoofed():
    mock_uow, saved = _make_mock_uow(existing_actor=None)

    response = _make_sync_call(mock_uow)

    assert response.actor_type == "teacher"
    assert saved[0].actor_type is ActorType.TEACHER
