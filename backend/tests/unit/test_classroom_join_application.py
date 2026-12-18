"""Tests for classroom session join."""

from datetime import datetime, timedelta, timezone
from unittest.mock import MagicMock
from uuid import uuid4

import pytest

from app.core.domain_errors import (
    IdempotencyConflictError,
    NotFoundError,
    PermissionDeniedError,
    SessionNotJoinableError,
)
from app.models.classroom import (
    ClassroomSession,
    SessionMemberRole,
    SessionStatus,
)
from app.models.identity import Actor, ActorStatus, ActorType
from app.services.classroom_join_application import (
    ClassroomJoinApplicationService,
)
from app.services.idempotency import IdempotencyKey, IdempotencyRecord

PEPPER = "test-only-pepper"
JOIN_CODE = "AB23CD"


@pytest.fixture
def student():
    return Actor(
        actor_id=uuid4(),
        actor_type=ActorType.STUDENT,
        display_name="Test Student",
        status=ActorStatus.ACTIVE,
    )


@pytest.fixture
def teacher():
    return Actor(
        actor_id=uuid4(),
        actor_type=ActorType.TEACHER,
        display_name="Test Teacher",
        status=ActorStatus.ACTIVE,
    )


@pytest.fixture
def inactive_student():
    return Actor(
        actor_id=uuid4(),
        actor_type=ActorType.STUDENT,
        display_name="Inactive Student",
        status=ActorStatus.SUSPENDED,
    )


@pytest.fixture
def guest():
    return Actor(
        actor_id=uuid4(),
        actor_type=ActorType.GUEST,
        display_name="Test Guest",
        status=ActorStatus.ACTIVE,
    )


@pytest.fixture
def idempotency_key(student):
    return IdempotencyKey(
        actor_id=student.actor_id,
        operation="join_classroom_session",
        key="student-join-test-001",
    )


@pytest.fixture
def active_session(student):
    now = datetime.now(timezone.utc)
    expires_at = now + timedelta(hours=4)
    return ClassroomSession(
        session_id=uuid4(),
        owner_actor_id=student.actor_id,
        join_code_hash="dummy-digest",
        created_at=now,
        expires_at=expires_at,
        status=SessionStatus.ACTIVE,
    )


@pytest.fixture
def expired_session(student):
    now = datetime.now(timezone.utc)
    created_at = now - timedelta(hours=5)
    expires_at = now - timedelta(hours=1)
    return ClassroomSession(
        session_id=uuid4(),
        owner_actor_id=student.actor_id,
        join_code_hash="dummy-digest",
        created_at=created_at,
        expires_at=expires_at,
        status=SessionStatus.ACTIVE,
    )


@pytest.fixture
def closed_session(student):
    now = datetime.now(timezone.utc)
    expires_at = now + timedelta(hours=4)
    return ClassroomSession(
        session_id=uuid4(),
        owner_actor_id=student.actor_id,
        join_code_hash="dummy-digest",
        created_at=now,
        expires_at=expires_at,
        status=SessionStatus.CLOSED,
    )


@pytest.fixture
def result_reference(student, active_session):
    now = datetime.now(timezone.utc)
    expires_at = now + timedelta(minutes=240)
    return (
        '{"session_id": "%s", "membership_id": "%s", '
        '"joined_at": "%s", "expires_at": "%s", '
        '"status": "active", "role": "participant"}'
        % (
            active_session.session_id,
            uuid4(),
            now.isoformat(),
            expires_at.isoformat(),
        )
    )


@pytest.fixture
def mock_uow():
    uow = MagicMock()
    uow._entered = True
    uow._connection = MagicMock()
    return uow


def test_student_joins_session_returns_membership(
    student, idempotency_key, result_reference, mock_uow, active_session
):
    mock_uow.idempotency.add_if_absent.return_value = True
    mock_uow.sessions.get_by_join_code_digest_for_update.return_value = (
        active_session
    )
    mock_uow.sessions.get_membership.return_value = None

    service = ClassroomJoinApplicationService(mock_uow)

    result = service.join_session(
        actor=student,
        idempotency_key=idempotency_key,
        request_fingerprint="fp-001",
        result_reference=result_reference,
        join_code=JOIN_CODE,
        pepper=PEPPER,
    )

    assert result.role is SessionMemberRole.PARTICIPANT
    assert result.session_id == active_session.session_id
    assert result.status == SessionStatus.ACTIVE
    mock_uow.sessions.add_membership.assert_called_once()


def test_retry_same_key_same_join_code_returns_original(
    student, idempotency_key, result_reference, mock_uow, active_session
):
    mock_uow.idempotency.add_if_absent.return_value = False

    existing_record = IdempotencyRecord(
        idempotency_key=idempotency_key,
        request_fingerprint="fp-001",
        result_reference=result_reference,
    )
    mock_uow.idempotency.get_by_key.return_value = existing_record

    service = ClassroomJoinApplicationService(mock_uow)

    result = service.join_session(
        actor=student,
        idempotency_key=idempotency_key,
        request_fingerprint="fp-001",
        result_reference=result_reference,
        join_code=JOIN_CODE,
        pepper=PEPPER,
    )

    assert result.role is SessionMemberRole.PARTICIPANT
    assert result.session_id == active_session.session_id
    mock_uow.sessions.add_membership.assert_not_called()


def test_retry_same_key_different_join_code_raises_conflict(
    student, idempotency_key, result_reference, mock_uow, active_session
):
    mock_uow.idempotency.add_if_absent.return_value = False

    existing_record = IdempotencyRecord(
        idempotency_key=idempotency_key,
        request_fingerprint="fp-001",
        result_reference=result_reference,
    )
    mock_uow.idempotency.get_by_key.return_value = existing_record

    service = ClassroomJoinApplicationService(mock_uow)

    with pytest.raises(IdempotencyConflictError):
        service.join_session(
            actor=student,
            idempotency_key=idempotency_key,
            request_fingerprint="fp-002",
            result_reference=result_reference,
            join_code=JOIN_CODE,
            pepper=PEPPER,
        )


def test_teacher_cannot_join_session(
    teacher, idempotency_key, result_reference, mock_uow, active_session
):
    mock_uow.idempotency.add_if_absent.return_value = True

    service = ClassroomJoinApplicationService(mock_uow)

    with pytest.raises(PermissionDeniedError):
        service.join_session(
            actor=teacher,
            idempotency_key=idempotency_key,
            request_fingerprint="fp-001",
            result_reference=result_reference,
            join_code=JOIN_CODE,
            pepper=PEPPER,
        )


def test_guest_cannot_join_session(
    guest, idempotency_key, result_reference, mock_uow, active_session
):
    mock_uow.idempotency.add_if_absent.return_value = True

    service = ClassroomJoinApplicationService(mock_uow)

    with pytest.raises(PermissionDeniedError):
        service.join_session(
            actor=guest,
            idempotency_key=idempotency_key,
            request_fingerprint="fp-001",
            result_reference=result_reference,
            join_code=JOIN_CODE,
            pepper=PEPPER,
        )


def test_inactive_student_cannot_join(
    inactive_student, idempotency_key, result_reference, mock_uow, active_session
):
    mock_uow.idempotency.add_if_absent.return_value = True

    service = ClassroomJoinApplicationService(mock_uow)

    with pytest.raises(PermissionDeniedError):
        service.join_session(
            actor=inactive_student,
            idempotency_key=idempotency_key,
            request_fingerprint="fp-001",
            result_reference=result_reference,
            join_code=JOIN_CODE,
            pepper=PEPPER,
        )


def test_invalid_join_code_returns_not_found(
    student, idempotency_key, result_reference, mock_uow, active_session
):
    mock_uow.idempotency.add_if_absent.return_value = True
    mock_uow.sessions.get_by_join_code_digest_for_update.return_value = None

    service = ClassroomJoinApplicationService(mock_uow)

    with pytest.raises(NotFoundError):
        service.join_session(
            actor=student,
            idempotency_key=idempotency_key,
            request_fingerprint="fp-001",
            result_reference=result_reference,
            join_code="INVALID",
            pepper=PEPPER,
        )


def test_expired_session_rejected(
    student, idempotency_key, result_reference, mock_uow, expired_session
):
    mock_uow.idempotency.add_if_absent.return_value = True
    mock_uow.sessions.get_by_join_code_digest_for_update.return_value = (
        expired_session
    )

    service = ClassroomJoinApplicationService(mock_uow)

    with pytest.raises(SessionNotJoinableError):
        service.join_session(
            actor=student,
            idempotency_key=idempotency_key,
            request_fingerprint="fp-001",
            result_reference=result_reference,
            join_code=JOIN_CODE,
            pepper=PEPPER,
        )


def test_closed_session_rejected(
    student, idempotency_key, result_reference, mock_uow, closed_session
):
    mock_uow.idempotency.add_if_absent.return_value = True
    mock_uow.sessions.get_by_join_code_digest_for_update.return_value = (
        closed_session
    )

    service = ClassroomJoinApplicationService(mock_uow)

    with pytest.raises(SessionNotJoinableError):
        service.join_session(
            actor=student,
            idempotency_key=idempotency_key,
            request_fingerprint="fp-001",
            result_reference=result_reference,
            join_code=JOIN_CODE,
            pepper=PEPPER,
        )


def test_existing_active_member_returns_membership(
    student, idempotency_key, result_reference, mock_uow, active_session
):
    mock_uow.idempotency.add_if_absent.return_value = True
    mock_uow.sessions.get_by_join_code_digest_for_update.return_value = (
        active_session
    )

    existing_membership = MagicMock()
    existing_membership.membership_id = uuid4()
    existing_membership.joined_at = datetime.now(timezone.utc)
    existing_membership.is_active = True
    existing_membership.role = SessionMemberRole.PARTICIPANT
    mock_uow.sessions.get_membership.return_value = existing_membership

    service = ClassroomJoinApplicationService(mock_uow)

    result = service.join_session(
        actor=student,
        idempotency_key=idempotency_key,
        request_fingerprint="fp-001",
        result_reference=result_reference,
        join_code=JOIN_CODE,
        pepper=PEPPER,
    )

    assert result.role is SessionMemberRole.PARTICIPANT
    assert result.membership_id == existing_membership.membership_id
    mock_uow.sessions.add_membership.assert_not_called()


def test_inactive_previous_membership_rejected(
    student, idempotency_key, result_reference, mock_uow, active_session
):
    mock_uow.idempotency.add_if_absent.return_value = True
    mock_uow.sessions.get_by_join_code_digest_for_update.return_value = (
        active_session
    )

    existing_membership = MagicMock()
    existing_membership.membership_id = uuid4()
    existing_membership.joined_at = datetime.now(timezone.utc)
    existing_membership.is_active = False
    existing_membership.role = SessionMemberRole.PARTICIPANT
    mock_uow.sessions.get_membership.return_value = existing_membership

    service = ClassroomJoinApplicationService(mock_uow)

    with pytest.raises(SessionNotJoinableError):
        service.join_session(
            actor=student,
            idempotency_key=idempotency_key,
            request_fingerprint="fp-001",
            result_reference=result_reference,
            join_code=JOIN_CODE,
            pepper=PEPPER,
        )
