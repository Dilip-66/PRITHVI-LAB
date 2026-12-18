"""Tests for classroom group management application service."""

from datetime import datetime, timedelta, timezone
from unittest.mock import MagicMock
from uuid import UUID, uuid4

import hashlib
import json
import pytest

from app.core.domain_errors import (
    ConflictError,
    NotFoundError,
    PermissionDeniedError,
    SessionNotJoinableError,
)
from app.models.classroom import (
    ClassroomGroup,
    ClassroomSession,
    GroupMemberRole,
    GroupMembership,
    GroupStatus,
    SessionMemberRole,
    SessionMembership,
    SessionStatus,
)
from app.models.identity import Actor, ActorStatus, ActorType
from app.services.classroom_group_application import (
    ClassroomGroupApplicationService,
)
from app.services.idempotency import IdempotencyKey, IdempotencyRecord


def _make_key(actor_id: UUID, operation: str, key: str) -> IdempotencyKey:
    return IdempotencyKey(actor_id=actor_id, operation=operation, key=key)


@pytest.fixture
def teacher():
    return Actor(
        actor_id=uuid4(),
        actor_type=ActorType.TEACHER,
        display_name="Teacher",
        status=ActorStatus.ACTIVE,
    )


@pytest.fixture
def student():
    return Actor(
        actor_id=uuid4(),
        actor_type=ActorType.STUDENT,
        display_name="Student",
        status=ActorStatus.ACTIVE,
    )


@pytest.fixture
def guest():
    return Actor(
        actor_id=uuid4(),
        actor_type=ActorType.GUEST,
        display_name="Guest",
        status=ActorStatus.ACTIVE,
    )


@pytest.fixture
def session(teacher):
    now = datetime.now(timezone.utc)
    expires_at = now + timedelta(hours=4)
    return ClassroomSession(
        session_id=uuid4(),
        owner_actor_id=teacher.actor_id,
        join_code_hash="dummy-digest",
        created_at=now,
        expires_at=expires_at,
        status=SessionStatus.ACTIVE,
    )


@pytest.fixture
def group(session, teacher):
    now = datetime.now(timezone.utc)
    return ClassroomGroup(
        group_id=uuid4(),
        session_id=session.session_id,
        name="Group A",
        created_at=now,
    )


@pytest.fixture
def membership(group, student):
    return GroupMembership(
        membership_id=uuid4(),
        group_id=group.group_id,
        session_id=group.session_id,
        actor_id=student.actor_id,
        joined_at=group.created_at,
        role=GroupMemberRole.MEMBER,
        is_active=True,
    )


@pytest.fixture
def session_membership(student, session):
    return SessionMembership(
        membership_id=uuid4(),
        session_id=session.session_id,
        actor_id=student.actor_id,
        joined_at=datetime.now(timezone.utc),
        role=SessionMemberRole.PARTICIPANT,
        is_active=True,
    )


@pytest.fixture
def uow():
    uow = MagicMock()
    uow._entered = True
    uow._connection = MagicMock()
    # Default: session ownership check passes (session exists and is owned by teacher)
    uow.sessions.get_by_id.return_value = None
    uow.actors.get_by_id.return_value = None
    return uow


# ------------------------------------------------------------------
# Authorization tests
# ------------------------------------------------------------------

def test_teacher_can_create_group(teacher, session, group, uow):
    uow.sessions.get_by_id.return_value = session
    uow.groups.lock_session.return_value = True
    uow.idempotency.add_if_absent.return_value = True

    service = ClassroomGroupApplicationService(uow)

    result = service.create_group(
        actor=teacher,
        session_id=session.session_id,
        name="Group B",
        idempotency_key=_make_key(teacher.actor_id, "create_group", "key-001"),
    )

    assert result.replayed is False
    assert result.data["name"] == "Group B"
    uow.groups.save.assert_called_once()


def test_student_cannot_create_group(student, session, uow):
    uow.sessions.get_by_id.return_value = session
    uow.groups.lock_session.return_value = True

    service = ClassroomGroupApplicationService(uow)

    with pytest.raises(PermissionDeniedError):
        service.create_group(
            actor=student,
            session_id=session.session_id,
            name="Group B",
            idempotency_key=_make_key(student.actor_id, "create_group", "key-001"),
        )


def test_guest_cannot_create_group(guest, session, uow):
    uow.sessions.get_by_id.return_value = session
    uow.groups.lock_session.return_value = True

    service = ClassroomGroupApplicationService(uow)

    with pytest.raises(PermissionDeniedError):
        service.create_group(
            actor=guest,
            session_id=session.session_id,
            name="Group B",
            idempotency_key=_make_key(guest.actor_id, "create_group", "key-001"),
        )


def test_non_owner_teacher_cannot_create_group(teacher, session, uow):
    """A teacher who is not the session owner cannot create groups."""
    other_teacher = Actor(
        actor_id=uuid4(),
        actor_type=ActorType.TEACHER,
        display_name="Other Teacher",
        status=ActorStatus.ACTIVE,
    )
    uow.sessions.get_by_id.return_value = session
    uow.groups.lock_session.return_value = True

    service = ClassroomGroupApplicationService(uow)

    with pytest.raises(PermissionDeniedError):
        service.create_group(
            actor=other_teacher,
            session_id=session.session_id,
            name="Group B",
            idempotency_key=_make_key(other_teacher.actor_id, "create_group", "key-001"),
        )


# ------------------------------------------------------------------
# Create group tests
# ------------------------------------------------------------------

def test_create_group_session_not_found(teacher, uow):
    uow.groups.lock_session.return_value = False

    service = ClassroomGroupApplicationService(uow)

    with pytest.raises(NotFoundError):
        service.create_group(
            actor=teacher,
            session_id=uuid4(),
            name="Group B",
            idempotency_key=_make_key(teacher.actor_id, "create_group", "key-001"),
        )


def test_create_group_closed_session(teacher, uow):
    closed_session = ClassroomSession(
        session_id=uuid4(),
        owner_actor_id=teacher.actor_id,
        join_code_hash="dummy-digest",
        created_at=datetime.now(timezone.utc),
        expires_at=datetime.now(timezone.utc) + timedelta(hours=4),
        status=SessionStatus.CLOSED,
    )
    uow.sessions.get_by_id.return_value = closed_session
    uow.groups.lock_session.return_value = True

    service = ClassroomGroupApplicationService(uow)

    with pytest.raises(SessionNotJoinableError):
        service.create_group(
            actor=teacher,
            session_id=closed_session.session_id,
            name="Group B",
            idempotency_key=_make_key(teacher.actor_id, "create_group", "key-001"),
        )


def test_create_group_idempotent_replay(teacher, session, group, uow):
    uow.sessions.get_by_id.return_value = session
    uow.groups.lock_session.return_value = True
    uow.idempotency.add_if_absent.return_value = False

    now_iso = datetime.now(timezone.utc).isoformat()
    fingerprint = hashlib.sha256(
        json.dumps(
            {"operation": "create_group", "session_id": str(session.session_id), "name": "Group A"},
            sort_keys=True,
        ).encode("utf-8")
    ).hexdigest()
    existing_record = IdempotencyRecord(
        idempotency_key=_make_key(teacher.actor_id, "create_group", "key-001"),
        request_fingerprint=fingerprint,
        result_reference=(
            '{"operation": "create_group", "group_id": "%s", "session_id": "%s", '
            '"name": "Group A", "status": "active", "created_at": "%s"}'
            % (group.group_id, session.session_id, now_iso)
        ),
    )
    uow.idempotency.get_by_key.return_value = existing_record

    service = ClassroomGroupApplicationService(uow)

    result = service.create_group(
        actor=teacher,
        session_id=session.session_id,
        name="Group A",
        idempotency_key=_make_key(teacher.actor_id, "create_group", "key-001"),
    )

    assert result.replayed is True
    assert result.data["group_id"] == str(group.group_id)
    uow.groups.save.assert_not_called()


# ------------------------------------------------------------------
# Rename group tests
# ------------------------------------------------------------------

def test_rename_group(teacher, session, group, uow):
    uow.sessions.get_by_id.return_value = session
    uow.groups.get_by_id_for_update.return_value = group
    uow.groups.lock_session.return_value = True
    uow.idempotency.add_if_absent.return_value = True

    service = ClassroomGroupApplicationService(uow)

    result = service.rename_group(
        actor=teacher,
        group_id=group.group_id,
        name="Group B",
        idempotency_key=_make_key(teacher.actor_id, "rename_group", "key-001"),
    )

    assert result.replayed is False
    assert result.data["name"] == "Group B"
    uow.groups.save.assert_called_once()


def test_rename_group_non_owner(teacher, session, group, uow):
    other_teacher = Actor(
        actor_id=uuid4(),
        actor_type=ActorType.TEACHER,
        display_name="Other Teacher",
        status=ActorStatus.ACTIVE,
    )
    uow.sessions.get_by_id.return_value = session
    uow.groups.get_by_id_for_update.return_value = group

    service = ClassroomGroupApplicationService(uow)

    with pytest.raises(PermissionDeniedError):
        service.rename_group(
            actor=other_teacher,
            group_id=group.group_id,
            name="Group B",
            idempotency_key=_make_key(other_teacher.actor_id, "rename_group", "key-001"),
        )


# ------------------------------------------------------------------
# Archive group tests
# ------------------------------------------------------------------

def test_archive_group_deactivates_memberships(
    teacher, session, group, uow, membership
):
    uow.sessions.get_by_id.return_value = session
    uow.groups.get_by_id_for_update.return_value = group
    uow.groups.lock_session.return_value = True
    uow.groups.list_memberships.return_value = [membership]
    uow.idempotency.add_if_absent.return_value = True

    service = ClassroomGroupApplicationService(uow)

    result = service.archive_group(
        actor=teacher,
        group_id=group.group_id,
        idempotency_key=_make_key(teacher.actor_id, "archive_group", "key-001"),
    )

    assert result.data["status"] == "archived"
    uow.groups.save.assert_called_once()
    uow.groups.save_membership.assert_called_once()


# ------------------------------------------------------------------
# Assign student tests
# ------------------------------------------------------------------

def test_assign_student_to_group(
    teacher, student, session, group, uow, session_membership, membership
):
    uow.sessions.get_by_id.return_value = session
    uow.groups.lock_session.return_value = True
    uow.sessions.get_by_id.return_value = session
    uow.groups.get_by_id_for_update.return_value = group
    uow.sessions.get_membership.return_value = session_membership
    uow.groups.get_active_membership_for_session.return_value = None
    uow.actors.get_by_id.return_value = student
    uow.idempotency.add_if_absent.return_value = True

    service = ClassroomGroupApplicationService(uow)

    result = service.assign_student(
        actor=teacher,
        group_id=group.group_id,
        student_actor_id=student.actor_id,
        idempotency_key=_make_key(teacher.actor_id, "assign_student", "key-001"),
    )

    assert result.replayed is False
    assert result.data["student_actor_id"] == str(student.actor_id)
    uow.groups.add_membership.assert_called_once()


def test_assign_student_already_in_different_group(
    teacher, student, session, group, uow, session_membership
):
    uow.sessions.get_by_id.return_value = session
    uow.groups.lock_session.return_value = True
    uow.sessions.get_by_id.return_value = session
    uow.groups.get_by_id_for_update.return_value = group
    uow.sessions.get_membership.return_value = session_membership
    uow.actors.get_by_id.return_value = student

    existing = GroupMembership(
        membership_id=uuid4(),
        group_id=uuid4(),
        session_id=session.session_id,
        actor_id=student.actor_id,
        joined_at=datetime.now(timezone.utc),
        role=GroupMemberRole.MEMBER,
        is_active=True,
    )
    uow.groups.get_active_membership_for_session.return_value = existing
    uow.idempotency.add_if_absent.return_value = True

    service = ClassroomGroupApplicationService(uow)

    with pytest.raises(ConflictError):
        service.assign_student(
            actor=teacher,
            group_id=group.group_id,
            student_actor_id=student.actor_id,
            idempotency_key=_make_key(teacher.actor_id, "assign_student", "key-001"),
        )


def test_assign_student_idempotent_same_group(
    teacher, student, session, group, uow, session_membership, membership
):
    uow.sessions.get_by_id.return_value = session
    uow.groups.lock_session.return_value = True
    uow.sessions.get_by_id.return_value = session
    uow.groups.get_by_id_for_update.return_value = group
    uow.sessions.get_membership.return_value = session_membership
    uow.groups.get_active_membership_for_session.return_value = membership
    uow.actors.get_by_id.return_value = student
    uow.idempotency.add_if_absent.return_value = True

    service = ClassroomGroupApplicationService(uow)

    result = service.assign_student(
        actor=teacher,
        group_id=group.group_id,
        student_actor_id=student.actor_id,
        idempotency_key=_make_key(teacher.actor_id, "assign_student", "key-001"),
    )

    assert result.replayed is False
    uow.groups.add_membership.assert_not_called()
    uow.groups.save_membership.assert_called_once()


def test_assign_student_target_not_student(teacher, session, group, uow, session_membership):
    """Assigning a teacher as a student should be rejected."""
    other_teacher = Actor(
        actor_id=uuid4(),
        actor_type=ActorType.TEACHER,
        display_name="Other Teacher",
        status=ActorStatus.ACTIVE,
    )
    uow.sessions.get_by_id.return_value = session
    uow.groups.lock_session.return_value = True
    uow.sessions.get_by_id.return_value = session
    uow.groups.get_by_id_for_update.return_value = group
    uow.sessions.get_membership.return_value = session_membership
    uow.actors.get_by_id.return_value = other_teacher
    uow.idempotency.add_if_absent.return_value = True

    service = ClassroomGroupApplicationService(uow)

    with pytest.raises(PermissionDeniedError):
        service.assign_student(
            actor=teacher,
            group_id=group.group_id,
            student_actor_id=other_teacher.actor_id,
            idempotency_key=_make_key(teacher.actor_id, "assign_student", "key-001"),
        )


def test_assign_student_target_not_found(teacher, session, group, uow, session_membership):
    """Assigning a non-existent actor should be rejected."""
    uow.sessions.get_by_id.return_value = session
    uow.groups.lock_session.return_value = True
    uow.sessions.get_by_id.return_value = session
    uow.groups.get_by_id_for_update.return_value = group
    uow.sessions.get_membership.return_value = session_membership
    uow.actors.get_by_id.return_value = None
    uow.idempotency.add_if_absent.return_value = True

    service = ClassroomGroupApplicationService(uow)

    with pytest.raises(NotFoundError):
        service.assign_student(
            actor=teacher,
            group_id=group.group_id,
            student_actor_id=uuid4(),
            idempotency_key=_make_key(teacher.actor_id, "assign_student", "key-001"),
        )


# ------------------------------------------------------------------
# Move student tests
# ------------------------------------------------------------------

def test_move_student_deactivates_source_and_activates_target(
    teacher, student, session, group, uow, session_membership, membership
):
    target = ClassroomGroup(
        group_id=uuid4(),
        session_id=group.session_id,
        name="Group B",
        created_at=datetime.now(timezone.utc),
    )
    source_membership = GroupMembership(
        membership_id=uuid4(),
        group_id=group.group_id,
        session_id=group.session_id,
        actor_id=student.actor_id,
        joined_at=datetime.now(timezone.utc),
        role=GroupMemberRole.MEMBER,
        is_active=True,
    )

    uow.sessions.get_by_id.return_value = session
    uow.groups.lock_session.return_value = True
    uow.sessions.get_by_id.return_value = session
    uow.groups.get_by_id_for_update.side_effect = [group, target]
    uow.sessions.get_membership.return_value = session_membership
    uow.groups.get_membership.side_effect = [source_membership, None]
    uow.groups.get_active_membership_for_session.return_value = source_membership
    uow.actors.get_by_id.return_value = student
    uow.idempotency.add_if_absent.return_value = True

    service = ClassroomGroupApplicationService(uow)

    result = service.move_student(
        actor=teacher,
        source_group_id=group.group_id,
        target_group_id=target.group_id,
        student_actor_id=student.actor_id,
        idempotency_key=_make_key(teacher.actor_id, "move_student", "key-001"),
    )

    assert result.data["moved"] is True
    assert result.data["group_id"] == str(target.group_id)
    assert uow.groups.save_membership.call_count >= 1


def test_move_student_cross_session_rejected(
    teacher, student, session, group, uow, session_membership
):
    other_session_id = uuid4()
    target = ClassroomGroup(
        group_id=uuid4(),
        session_id=other_session_id,
        name="Group B",
        created_at=datetime.now(timezone.utc),
    )

    uow.sessions.get_by_id.return_value = session
    uow.groups.lock_session.return_value = True
    uow.sessions.get_by_id.return_value = session
    uow.groups.get_by_id_for_update.side_effect = [group, target]

    service = ClassroomGroupApplicationService(uow)

    with pytest.raises(ConflictError):
        service.move_student(
            actor=teacher,
            source_group_id=group.group_id,
            target_group_id=target.group_id,
            student_actor_id=student.actor_id,
            idempotency_key=_make_key(teacher.actor_id, "move_student", "key-001"),
        )


# ------------------------------------------------------------------
# Appoint leader tests
# ------------------------------------------------------------------

def test_appoint_leader_demotes_previous(
    teacher, student, session, group, uow, session_membership, membership
):
    uow.sessions.get_by_id.return_value = session
    uow.groups.lock_session.return_value = True
    uow.sessions.get_by_id.return_value = session
    uow.groups.get_by_id_for_update.return_value = group
    uow.sessions.get_membership.return_value = session_membership
    uow.groups.get_membership.return_value = membership
    uow.groups.list_memberships.return_value = [membership]
    uow.actors.get_by_id.return_value = student
    uow.idempotency.add_if_absent.return_value = True

    service = ClassroomGroupApplicationService(uow)

    result = service.appoint_leader(
        actor=teacher,
        group_id=group.group_id,
        student_actor_id=student.actor_id,
        idempotency_key=_make_key(teacher.actor_id, "appoint_leader", "key-001"),
    )

    assert result.data["role"] == "leader"
    assert uow.groups.save_membership.call_count >= 1


# ------------------------------------------------------------------
# Remove student tests
# ------------------------------------------------------------------

def test_remove_student_from_group(
    teacher, student, session, group, uow, membership
):
    uow.sessions.get_by_id.return_value = session
    uow.groups.lock_session.return_value = True
    uow.sessions.get_by_id.return_value = session
    uow.groups.get_by_id_for_update.return_value = group
    uow.groups.get_membership.return_value = membership
    uow.actors.get_by_id.return_value = student
    uow.idempotency.add_if_absent.return_value = True

    service = ClassroomGroupApplicationService(uow)

    result = service.remove_student(
        actor=teacher,
        group_id=group.group_id,
        student_actor_id=student.actor_id,
        idempotency_key=_make_key(teacher.actor_id, "remove_student", "key-001"),
    )

    assert result.data["status"] == "inactive"
    uow.groups.save_membership.assert_called_once()


# ------------------------------------------------------------------
# List groups tests
# ------------------------------------------------------------------

def test_list_groups(teacher, session, group, uow):
    uow.sessions.get_by_id.return_value = session
    uow.groups.list_by_session.return_value = [group]
    uow.groups.list_memberships.return_value = []

    service = ClassroomGroupApplicationService(uow)

    result = service.list_groups(actor=teacher, session_id=session.session_id)

    assert len(result) == 1
    assert result[0]["group_id"] == str(group.group_id)
    assert result[0]["name"] == "Group A"


def test_list_groups_non_owner_rejected(teacher, session, group, uow):
    other_teacher = Actor(
        actor_id=uuid4(),
        actor_type=ActorType.TEACHER,
        display_name="Other Teacher",
        status=ActorStatus.ACTIVE,
    )
    uow.sessions.get_by_id.return_value = session

    service = ClassroomGroupApplicationService(uow)

    with pytest.raises(PermissionDeniedError):
        service.list_groups(actor=other_teacher, session_id=session.session_id)


# ------------------------------------------------------------------
# Archived group guard tests
# ------------------------------------------------------------------

@pytest.fixture
def archived_group(session):
    now = datetime.now(timezone.utc)
    return ClassroomGroup(
        group_id=uuid4(),
        session_id=session.session_id,
        name="Group A",
        created_at=now - timedelta(hours=1),
        status=GroupStatus.ARCHIVED,
        archived_at=now,
    )


@pytest.fixture
def archived_membership(archived_group, student):
    return GroupMembership(
        membership_id=uuid4(),
        group_id=archived_group.group_id,
        session_id=archived_group.session_id,
        actor_id=student.actor_id,
        joined_at=archived_group.created_at,
        role=GroupMemberRole.MEMBER,
        is_active=False,
    )


def _fingerprint(operation, **fields):
    payload = {"operation": operation}
    payload.update(fields)
    canonical = json.dumps(payload, sort_keys=True, default=str)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def test_rename_archived_group_conflict(teacher, session, archived_group, uow):
    uow.sessions.get_by_id.return_value = session
    uow.groups.get_by_id_for_update.return_value = archived_group
    uow.groups.lock_session.return_value = True
    uow.idempotency.add_if_absent.return_value = True

    service = ClassroomGroupApplicationService(uow)

    with pytest.raises(ConflictError, match="Archived groups cannot be modified"):
        service.rename_group(
            actor=teacher,
            group_id=archived_group.group_id,
            name="Group B",
            idempotency_key=_make_key(teacher.actor_id, "rename_group", "key-arch-1"),
        )
    uow.groups.save.assert_not_called()


def test_assign_student_to_archived_group_conflict(
    teacher, student, session, archived_group, uow, session_membership
):
    uow.sessions.get_by_id.return_value = session
    uow.groups.get_by_id_for_update.return_value = archived_group
    uow.groups.lock_session.return_value = True
    uow.sessions.get_membership.return_value = session_membership
    uow.groups.get_active_membership_for_session.return_value = None
    uow.actors.get_by_id.return_value = student
    uow.idempotency.add_if_absent.return_value = True

    service = ClassroomGroupApplicationService(uow)

    with pytest.raises(ConflictError, match="Archived groups cannot be modified"):
        service.assign_student(
            actor=teacher,
            group_id=archived_group.group_id,
            student_actor_id=student.actor_id,
            idempotency_key=_make_key(teacher.actor_id, "assign_student", "key-arch-2"),
        )
    uow.groups.add_membership.assert_not_called()
    uow.groups.save_membership.assert_not_called()


def test_remove_student_from_archived_group_conflict(
    teacher, student, session, archived_group, uow, archived_membership
):
    uow.sessions.get_by_id.return_value = session
    uow.groups.get_by_id_for_update.return_value = archived_group
    uow.groups.lock_session.return_value = True
    uow.groups.get_membership.return_value = archived_membership
    uow.idempotency.add_if_absent.return_value = True

    service = ClassroomGroupApplicationService(uow)

    with pytest.raises(ConflictError, match="Archived groups cannot be modified"):
        service.remove_student(
            actor=teacher,
            group_id=archived_group.group_id,
            student_actor_id=student.actor_id,
            idempotency_key=_make_key(teacher.actor_id, "remove_student", "key-arch-3"),
        )
    uow.groups.save_membership.assert_not_called()


def test_appoint_leader_in_archived_group_conflict(
    teacher, student, session, archived_group, uow, session_membership,
    archived_membership,
):
    uow.sessions.get_by_id.return_value = session
    uow.groups.get_by_id_for_update.return_value = archived_group
    uow.groups.lock_session.return_value = True
    uow.sessions.get_membership.return_value = session_membership
    uow.groups.get_membership.return_value = archived_membership
    uow.groups.list_memberships.return_value = [archived_membership]
    uow.actors.get_by_id.return_value = student
    uow.idempotency.add_if_absent.return_value = True

    service = ClassroomGroupApplicationService(uow)

    with pytest.raises(ConflictError, match="Archived groups cannot be modified"):
        service.appoint_leader(
            actor=teacher,
            group_id=archived_group.group_id,
            student_actor_id=student.actor_id,
            idempotency_key=_make_key(teacher.actor_id, "appoint_leader", "key-arch-4"),
        )
    uow.groups.save_membership.assert_not_called()


def test_move_student_from_archived_source_conflict(
    teacher, student, session, group, archived_group, uow, session_membership
):
    uow.sessions.get_by_id.return_value = session
    uow.groups.get_by_id_for_update.side_effect = [archived_group, group]
    uow.groups.lock_session.return_value = True
    uow.sessions.get_membership.return_value = session_membership
    uow.actors.get_by_id.return_value = student
    uow.idempotency.add_if_absent.return_value = True

    service = ClassroomGroupApplicationService(uow)

    with pytest.raises(ConflictError, match="Archived groups cannot be modified"):
        service.move_student(
            actor=teacher,
            source_group_id=archived_group.group_id,
            target_group_id=group.group_id,
            student_actor_id=student.actor_id,
            idempotency_key=_make_key(teacher.actor_id, "move_student", "key-arch-5"),
        )
    uow.groups.save_membership.assert_not_called()


def test_move_student_into_archived_target_conflict(
    teacher, student, session, group, archived_group, uow, session_membership,
    membership,
):
    uow.sessions.get_by_id.return_value = session
    uow.groups.get_by_id_for_update.side_effect = [group, archived_group]
    uow.groups.lock_session.return_value = True
    uow.sessions.get_membership.return_value = session_membership
    uow.groups.get_membership.return_value = membership
    uow.actors.get_by_id.return_value = student
    uow.idempotency.add_if_absent.return_value = True

    service = ClassroomGroupApplicationService(uow)

    with pytest.raises(ConflictError, match="Archived groups cannot be modified"):
        service.move_student(
            actor=teacher,
            source_group_id=group.group_id,
            target_group_id=archived_group.group_id,
            student_actor_id=student.actor_id,
            idempotency_key=_make_key(teacher.actor_id, "move_student", "key-arch-6"),
        )
    uow.groups.save_membership.assert_not_called()
    uow.groups.add_membership.assert_not_called()


def test_list_groups_includes_archived_groups_and_history(
    teacher, session, group, archived_group, uow, membership, archived_membership
):
    uow.sessions.get_by_id.return_value = session
    uow.groups.list_by_session.return_value = [group, archived_group]
    memberships_by_group = {
        group.group_id: [membership],
        archived_group.group_id: [archived_membership],
    }
    uow.groups.list_memberships.side_effect = (
        lambda group_id: memberships_by_group[group_id]
    )

    service = ClassroomGroupApplicationService(uow)

    result = service.list_groups(actor=teacher, session_id=session.session_id)

    assert len(result) == 2
    by_id = {entry["group_id"]: entry for entry in result}
    assert by_id[str(group.group_id)]["status"] == "active"
    assert by_id[str(archived_group.group_id)]["status"] == "archived"
    assert by_id[str(archived_group.group_id)]["archived_at"] is not None
    # Archived group's membership history is preserved, including inactive rows.
    archived_members = by_id[str(archived_group.group_id)]["members"]
    assert len(archived_members) == 1
    assert archived_members[0]["is_active"] is False
    assert archived_members[0]["actor_id"] == str(archived_membership.actor_id)


def test_rename_replay_after_archive_returns_original_result(
    teacher, session, archived_group, uow
):
    uow.sessions.get_by_id.return_value = session
    uow.groups.get_by_id_for_update.return_value = archived_group

    name = "Group B"
    existing_record = IdempotencyRecord(
        idempotency_key=_make_key(teacher.actor_id, "rename_group", "key-arch-7"),
        request_fingerprint=_fingerprint(
            "rename_group",
            group_id=str(archived_group.group_id),
            name=name,
        ),
        result_reference=(
            '{"operation": "rename_group", "group_id": "%s", '
            '"session_id": "%s", "name": "%s"}'
            % (archived_group.group_id, session.session_id, name)
        ),
    )
    uow.idempotency.add_if_absent.return_value = False
    uow.idempotency.get_by_key.return_value = existing_record

    service = ClassroomGroupApplicationService(uow)

    result = service.rename_group(
        actor=teacher,
        group_id=archived_group.group_id,
        name=name,
        idempotency_key=_make_key(teacher.actor_id, "rename_group", "key-arch-7"),
    )

    assert result.replayed is True
    assert result.data["name"] == name
    assert result.data["group_id"] == str(archived_group.group_id)
    uow.groups.save.assert_not_called()


def test_remove_replay_after_archive_returns_original_result(
    teacher, session, archived_group, uow, student
):
    uow.sessions.get_by_id.return_value = session
    uow.groups.get_by_id_for_update.return_value = archived_group

    membership_id = uuid4()
    existing_record = IdempotencyRecord(
        idempotency_key=_make_key(teacher.actor_id, "remove_student", "key-arch-8"),
        request_fingerprint=_fingerprint(
            "remove_student",
            group_id=str(archived_group.group_id),
            student_actor_id=str(student.actor_id),
        ),
        result_reference=(
            '{"operation": "remove_student", "membership_id": "%s", '
            '"group_id": "%s", "session_id": "%s", "student_actor_id": "%s"}'
            % (
                membership_id,
                archived_group.group_id,
                session.session_id,
                student.actor_id,
            )
        ),
    )
    uow.idempotency.add_if_absent.return_value = False
    uow.idempotency.get_by_key.return_value = existing_record

    service = ClassroomGroupApplicationService(uow)

    result = service.remove_student(
        actor=teacher,
        group_id=archived_group.group_id,
        student_actor_id=student.actor_id,
        idempotency_key=_make_key(teacher.actor_id, "remove_student", "key-arch-8"),
    )

    assert result.replayed is True
    assert result.data["status"] == "inactive"
    assert result.data["membership_id"] == str(membership_id)
    uow.groups.get_membership.assert_not_called()
    uow.groups.save_membership.assert_not_called()


def test_move_replay_after_archive_returns_original_result(
    teacher, session, group, archived_group, uow, student
):
    uow.sessions.get_by_id.return_value = session
    uow.groups.get_by_id_for_update.side_effect = [archived_group, group]

    membership_id = uuid4()
    existing_record = IdempotencyRecord(
        idempotency_key=_make_key(teacher.actor_id, "move_student", "key-arch-9"),
        request_fingerprint=_fingerprint(
            "move_student",
            source_group_id=str(archived_group.group_id),
            target_group_id=str(group.group_id),
            student_actor_id=str(student.actor_id),
        ),
        result_reference=(
            '{"operation": "move_student", "membership_id": "%s", '
            '"group_id": "%s", "session_id": "%s", "student_actor_id": "%s", '
            '"role": "member", "moved": true}'
            % (
                membership_id,
                group.group_id,
                session.session_id,
                student.actor_id,
            )
        ),
    )
    uow.idempotency.add_if_absent.return_value = False
    uow.idempotency.get_by_key.return_value = existing_record

    service = ClassroomGroupApplicationService(uow)

    result = service.move_student(
        actor=teacher,
        source_group_id=archived_group.group_id,
        target_group_id=group.group_id,
        student_actor_id=student.actor_id,
        idempotency_key=_make_key(teacher.actor_id, "move_student", "key-arch-9"),
    )

    assert result.replayed is True
    assert result.data["moved"] is True
    assert result.data["membership_id"] == str(membership_id)
    uow.groups.get_membership.assert_not_called()
    uow.groups.save_membership.assert_not_called()


def test_archive_already_archived_group_conflict(
    teacher, session, archived_group, uow, archived_membership
):
    """Archiving an archived group with a fresh idempotency key is a
    deterministic 409 ConflictError (documented on `archive_group`).
    Retrying the original archive request with the same key replays
    the stored result instead.
    """
    uow.sessions.get_by_id.return_value = session
    uow.groups.get_by_id_for_update.return_value = archived_group
    uow.groups.lock_session.return_value = True
    uow.groups.list_memberships.return_value = [archived_membership]
    uow.idempotency.add_if_absent.return_value = True

    service = ClassroomGroupApplicationService(uow)

    with pytest.raises(ConflictError, match="Archived groups cannot be modified"):
        service.archive_group(
            actor=teacher,
            group_id=archived_group.group_id,
            idempotency_key=_make_key(teacher.actor_id, "archive_group", "key-arch-10"),
        )
    uow.groups.save.assert_not_called()
    uow.groups.save_membership.assert_not_called()
