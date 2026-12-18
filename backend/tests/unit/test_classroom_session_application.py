"""Tests for classroom session creation."""

from datetime import datetime, timedelta, timezone
from unittest.mock import MagicMock
from uuid import uuid4

import pytest

from app.core.domain_errors import (
    ConflictError,
    IdempotencyConflictError,
    PermissionDeniedError,
)
from app.models.classroom import SessionMemberRole, SessionStatus
from app.models.identity import Actor, ActorStatus, ActorType
from app.security.join_codes import GeneratedJoinCode
from app.services.classroom_session_application import (
    ClassroomSessionApplicationService,
)
from app.services.idempotency import IdempotencyKey, IdempotencyRecord

PEPPER = "test-only-secret-pepper"


@pytest.fixture
def teacher():
    return Actor(
        actor_id=uuid4(),
        actor_type=ActorType.TEACHER,
        display_name="Test Teacher",
        status=ActorStatus.ACTIVE,
    )


@pytest.fixture
def student():
    return Actor(
        actor_id=uuid4(),
        actor_type=ActorType.STUDENT,
        display_name="Test Student",
        status=ActorStatus.ACTIVE,
    )


@pytest.fixture
def inactive_teacher():
    return Actor(
        actor_id=uuid4(),
        actor_type=ActorType.TEACHER,
        display_name="Inactive Teacher",
        status=ActorStatus.SUSPENDED,
    )


@pytest.fixture
def idempotency_key(teacher):
    return IdempotencyKey(
        actor_id=teacher.actor_id,
        operation="create_classroom_session",
        key="classroom-create-001",
    )


@pytest.fixture
def result_reference(teacher):
    session_id = uuid4()
    now = datetime.now(timezone.utc)
    expires_at = now + timedelta(minutes=240)
    return (
        '{"session_id": "%s", "owner_actor_id": "%s", '
        '"created_at": "%s", "expires_at": "%s", "status": "active"}'
        % (session_id, teacher.actor_id, now.isoformat(), expires_at.isoformat())
    )


@pytest.fixture
def mock_uow():
    uow = MagicMock()
    uow._entered = True
    uow._connection = MagicMock()
    return uow


def test_teacher_creates_session_returns_join_code(
    teacher, idempotency_key, result_reference, mock_uow
):
    mock_uow.idempotency.add_if_absent.return_value = True
    mock_uow.sessions.get_by_join_code_digest.return_value = None

    service = ClassroomSessionApplicationService(mock_uow)

    result = service.create_session(
        actor=teacher,
        idempotency_key=idempotency_key,
        request_fingerprint="fp-001",
        result_reference=result_reference,
        duration_minutes=240,
    )

    assert result.join_code_available is True
    assert result.join_code is not None
    assert len(result.join_code) == 6
    assert result.session_id is not None
    assert result.owner_actor_id == teacher.actor_id
    assert result.status == SessionStatus.ACTIVE
    mock_uow.sessions.save.assert_called_once()
    mock_uow.sessions.add_membership.assert_called_once()


def test_retry_same_key_same_fingerprint_returns_no_join_code(
    teacher, idempotency_key, result_reference, mock_uow
):
    mock_uow.idempotency.add_if_absent.return_value = False

    existing_record = IdempotencyRecord(
        idempotency_key=idempotency_key,
        request_fingerprint="fp-001",
        result_reference=result_reference,
    )
    mock_uow.idempotency.get_by_key.return_value = existing_record

    service = ClassroomSessionApplicationService(mock_uow)

    result = service.create_session(
        actor=teacher,
        idempotency_key=idempotency_key,
        request_fingerprint="fp-001",
        result_reference=result_reference,
        duration_minutes=240,
    )

    assert result.join_code_available is False
    assert result.join_code is None
    assert result.session_id is not None
    mock_uow.sessions.save.assert_not_called()


def test_retry_same_key_different_fingerprint_raises_conflict(
    teacher, idempotency_key, result_reference, mock_uow
):
    mock_uow.idempotency.add_if_absent.return_value = False

    existing_record = IdempotencyRecord(
        idempotency_key=idempotency_key,
        request_fingerprint="fp-001",
        result_reference=result_reference,
    )
    mock_uow.idempotency.get_by_key.return_value = existing_record

    service = ClassroomSessionApplicationService(mock_uow)

    with pytest.raises(IdempotencyConflictError):
        service.create_session(
            actor=teacher,
            idempotency_key=idempotency_key,
            request_fingerprint="fp-002",
            result_reference=result_reference,
            duration_minutes=240,
        )


def test_student_cannot_create_session(
    student, idempotency_key, result_reference, mock_uow
):
    mock_uow.idempotency.add_if_absent.return_value = True

    service = ClassroomSessionApplicationService(mock_uow)

    with pytest.raises(PermissionDeniedError):
        service.create_session(
            actor=student,
            idempotency_key=idempotency_key,
            request_fingerprint="fp-001",
            result_reference=result_reference,
            duration_minutes=240,
        )


def test_inactive_teacher_cannot_create_session(
    inactive_teacher, idempotency_key, result_reference, mock_uow
):
    mock_uow.idempotency.add_if_absent.return_value = True

    service = ClassroomSessionApplicationService(mock_uow)

    with pytest.raises(PermissionDeniedError):
        service.create_session(
            actor=inactive_teacher,
            idempotency_key=idempotency_key,
            request_fingerprint="fp-001",
            result_reference=result_reference,
            duration_minutes=240,
        )


def test_join_code_collision_retries(
    teacher, idempotency_key, result_reference, mock_uow
):
    mock_uow.idempotency.add_if_absent.return_value = True

    # First call returns an existing session (collision), second returns None.
    existing_session = MagicMock()
    mock_uow.sessions.get_by_join_code_digest.side_effect = [
        existing_session,
        None,
    ]

    service = ClassroomSessionApplicationService(mock_uow)

    result = service.create_session(
        actor=teacher,
        idempotency_key=idempotency_key,
        request_fingerprint="fp-001",
        result_reference=result_reference,
        duration_minutes=240,
    )

    assert result.join_code_available is True
    assert mock_uow.sessions.get_by_join_code_digest.call_count == 2


def test_result_reference_invalid_json_raises_valueerror(
    teacher, idempotency_key, mock_uow
):
    mock_uow.idempotency.add_if_absent.return_value = True

    service = ClassroomSessionApplicationService(mock_uow)

    with pytest.raises(ValueError):
        service.create_session(
            actor=teacher,
            idempotency_key=idempotency_key,
            request_fingerprint="fp-001",
            result_reference="not-json",
            duration_minutes=240,
        )
