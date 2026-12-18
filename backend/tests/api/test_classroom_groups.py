"""API tests for classroom group management."""

import hashlib
import json
from datetime import datetime, timedelta, timezone
from unittest.mock import MagicMock
from uuid import uuid4

import pytest
from fastapi import FastAPI, Request
from fastapi.testclient import TestClient

from app.api.dependencies import get_current_actor, get_unit_of_work
from app.api.v1.classrooms import router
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
from app.models.identity import Actor, ActorType
from app.services.idempotency import IdempotencyKey, IdempotencyRecord


def _fingerprint(operation: str, **fields) -> str:
    """Compute the SHA-256 idempotency fingerprint the service uses."""
    payload = {"operation": operation}
    payload.update(fields)
    canonical = json.dumps(payload, sort_keys=True, default=str)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def _result_reference(operation: str, **fields) -> str:
    payload = {"operation": operation}
    payload.update(fields)
    return json.dumps(payload, default=str)


@pytest.fixture
def teacher():
    return Actor(
        actor_id=uuid4(),
        actor_type=ActorType.TEACHER,
        display_name="API Teacher",
    )


@pytest.fixture
def other_teacher():
    return Actor(
        actor_id=uuid4(),
        actor_type=ActorType.TEACHER,
        display_name="Other API Teacher",
    )


@pytest.fixture
def student():
    return Actor(
        actor_id=uuid4(),
        actor_type=ActorType.STUDENT,
        display_name="API Student",
    )


@pytest.fixture
def guest():
    return Actor(
        actor_id=uuid4(),
        actor_type=ActorType.GUEST,
        display_name="API Guest",
    )


@pytest.fixture
def session(teacher):
    now = datetime.now(timezone.utc)
    return ClassroomSession(
        session_id=uuid4(),
        owner_actor_id=teacher.actor_id,
        join_code_hash="dummy-digest",
        created_at=now,
        expires_at=now + timedelta(hours=4),
        status=SessionStatus.ACTIVE,
    )


@pytest.fixture
def group(session):
    return ClassroomGroup(
        group_id=uuid4(),
        session_id=session.session_id,
        name="Group A",
        created_at=datetime.now(timezone.utc),
    )


@pytest.fixture
def target_group(session):
    return ClassroomGroup(
        group_id=uuid4(),
        session_id=session.session_id,
        name="Group B",
        created_at=datetime.now(timezone.utc),
    )


@pytest.fixture
def membership(group, student):
    return GroupMembership(
        membership_id=uuid4(),
        group_id=group.group_id,
        session_id=group.session_id,
        actor_id=student.actor_id,
        joined_at=datetime.now(timezone.utc),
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
def api_setup(teacher):
    """Override dependencies so tests don't contact Supabase or a real DB."""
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
    return client, mock_uow, app


def _post(client, path: str, payload: dict, key: str):
    return client.post(
        path,
        headers={
            "Authorization": "Bearer fake-token",
            "Idempotency-Key": key,
            "Content-Type": "application/json",
        },
        json=payload,
    )


def _patch(client, path: str, payload: dict, key: str):
    return client.patch(
        path,
        headers={
            "Authorization": "Bearer fake-token",
            "Idempotency-Key": key,
            "Content-Type": "application/json",
        },
        json=payload,
    )


def _delete(client, path: str, key: str):
    return client.delete(
        path,
        headers={
            "Authorization": "Bearer fake-token",
            "Idempotency-Key": key,
            "Content-Type": "application/json",
        },
    )


# ------------------------------------------------------------------
# Create group
# ------------------------------------------------------------------

def test_create_group_returns_201(api_setup, teacher, session, group):
    client, mock_uow, _app = api_setup
    mock_uow.sessions.get_by_id.return_value = session
    mock_uow.groups.lock_session.return_value = True

    response = _post(
        client,
        f"/classrooms/sessions/{session.session_id}/groups",
        {"name": "Group A"},
        "group-create-001",
    )

    assert response.status_code == 201
    body = response.json()
    assert body["replayed"] is False
    assert body["data"]["name"] == "Group A"
    assert body["data"]["status"] == "active"
    mock_uow.groups.save.assert_called_once()


def test_create_group_replay_returns_200_with_stored_data(api_setup, teacher, session, group):
    client, mock_uow, _app = api_setup
    mock_uow.sessions.get_by_id.return_value = session
    mock_uow.groups.lock_session.return_value = True

    group_id = uuid4()
    now_iso = datetime.now(timezone.utc).isoformat()
    existing_record = IdempotencyRecord(
        idempotency_key=IdempotencyKey(
            actor_id=teacher.actor_id,
            operation="create_classroom_group",
            key="group-create-replay-001",
        ),
        request_fingerprint=_fingerprint(
            "create_group",
            session_id=str(session.session_id),
            name="Group A",
        ),
        result_reference=_result_reference(
            "create_group",
            group_id=str(group_id),
            session_id=str(session.session_id),
            name="Group A",
            status="active",
            created_at=now_iso,
        ),
    )
    mock_uow.idempotency.add_if_absent = lambda record: False
    mock_uow.idempotency.get_by_key.return_value = existing_record

    response = _post(
        client,
        f"/classrooms/sessions/{session.session_id}/groups",
        {"name": "Group A"},
        "group-create-replay-001",
    )

    assert response.status_code == 200
    body = response.json()
    assert body["replayed"] is True
    assert body["data"]["group_id"] == str(group_id)
    assert body["data"]["name"] == "Group A"
    mock_uow.groups.save.assert_not_called()


def test_create_group_non_owner_teacher_forbidden(api_setup, teacher, session):
    client, mock_uow, app = api_setup
    mock_uow.sessions.get_by_id.return_value = session
    mock_uow.groups.lock_session.return_value = True

    other = Actor(
        actor_id=uuid4(),
        actor_type=ActorType.TEACHER,
        display_name="Other API Teacher",
    )
    app.dependency_overrides[get_current_actor] = lambda: other

    response = _post(
        client,
        f"/classrooms/sessions/{session.session_id}/groups",
        {"name": "Group A"},
        "group-create-002",
    )

    assert response.status_code == 403
    mock_uow.groups.save.assert_not_called()


def test_create_group_student_forbidden(api_setup, session, student):
    client, mock_uow, app = api_setup

    app.dependency_overrides[get_current_actor] = lambda: student

    response = _post(
        client,
        f"/classrooms/sessions/{session.session_id}/groups",
        {"name": "Group A"},
        "group-create-003",
    )

    assert response.status_code == 403


def test_create_group_guest_forbidden(api_setup, session, guest):
    client, mock_uow, app = api_setup

    app.dependency_overrides[get_current_actor] = lambda: guest

    response = _post(
        client,
        f"/classrooms/sessions/{session.session_id}/groups",
        {"name": "Group A"},
        "group-create-004",
    )

    assert response.status_code == 403


def test_create_group_closed_session_conflict(api_setup, teacher, session):
    client, mock_uow, _app = api_setup
    closed_session = ClassroomSession(
        session_id=session.session_id,
        owner_actor_id=teacher.actor_id,
        join_code_hash="dummy-digest",
        created_at=datetime.now(timezone.utc),
        expires_at=datetime.now(timezone.utc) + timedelta(hours=4),
        status=SessionStatus.CLOSED,
    )
    mock_uow.sessions.get_by_id.return_value = closed_session
    mock_uow.groups.lock_session.return_value = True

    response = _post(
        client,
        f"/classrooms/sessions/{session.session_id}/groups",
        {"name": "Group A"},
        "group-create-005",
    )

    assert response.status_code == 409


def test_create_group_session_not_found(api_setup, teacher):
    client, mock_uow, _app = api_setup
    mock_uow.sessions.get_by_id.return_value = None
    mock_uow.groups.lock_session.return_value = False

    response = _post(
        client,
        f"/classrooms/sessions/{uuid4()}/groups",
        {"name": "Group A"},
        "group-create-006",
    )

    assert response.status_code == 404


# ------------------------------------------------------------------
# Rename group
# ------------------------------------------------------------------

def test_rename_group_returns_200(api_setup, group, session):
    client, mock_uow, _app = api_setup
    mock_uow.sessions.get_by_id.return_value = session
    mock_uow.groups.get_by_id_for_update.return_value = group
    mock_uow.groups.lock_session.return_value = True

    response = _patch(
        client,
        f"/classrooms/groups/{group.group_id}",
        {"name": "Group B"},
        "group-rename-001",
    )

    assert response.status_code == 200
    body = response.json()
    assert body["replayed"] is False
    assert body["data"]["name"] == "Group B"
    mock_uow.groups.save.assert_called_once()


def test_rename_group_replay_returns_stored_data(api_setup, group, teacher, session):
    client, mock_uow, _app = api_setup
    mock_uow.sessions.get_by_id.return_value = session
    mock_uow.groups.get_by_id_for_update.return_value = group
    mock_uow.groups.lock_session.return_value = True

    existing_record = IdempotencyRecord(
        idempotency_key=IdempotencyKey(
            actor_id=teacher.actor_id,
            operation="rename_classroom_group",
            key="group-rename-replay-001",
        ),
        request_fingerprint=_fingerprint(
            "rename_group",
            group_id=str(group.group_id),
            name="Group B",
        ),
        result_reference=_result_reference(
            "rename_group",
            group_id=str(group.group_id),
            session_id=str(group.session_id),
            name="Group B",
            status="active",
        ),
    )
    mock_uow.idempotency.add_if_absent = lambda record: False
    mock_uow.idempotency.get_by_key.return_value = existing_record

    response = _patch(
        client,
        f"/classrooms/groups/{group.group_id}",
        {"name": "Group B"},
        "group-rename-replay-001",
    )

    assert response.status_code == 200
    body = response.json()
    assert body["replayed"] is True
    assert body["data"]["name"] == "Group B"
    mock_uow.groups.save.assert_not_called()


def test_rename_group_not_found(api_setup, group):
    client, mock_uow, _app = api_setup
    mock_uow.groups.get_by_id_for_update.return_value = None

    response = _patch(
        client,
        f"/classrooms/groups/{group.group_id}",
        {"name": "Group B"},
        "group-rename-002",
    )

    assert response.status_code == 404


# ------------------------------------------------------------------
# Archive group
# ------------------------------------------------------------------

def test_archive_group_returns_200_and_deactivates_memberships(
    api_setup, group, membership, session
):
    client, mock_uow, _app = api_setup
    mock_uow.sessions.get_by_id.return_value = session
    mock_uow.groups.get_by_id_for_update.return_value = group
    mock_uow.groups.lock_session.return_value = True
    mock_uow.groups.list_memberships.return_value = [membership]

    response = client.post(
        f"/classrooms/groups/{group.group_id}/archive",
        headers={
            "Authorization": "Bearer fake-token",
            "Idempotency-Key": "group-archive-001",
            "Content-Type": "application/json",
        },
    )

    assert response.status_code == 200
    body = response.json()
    assert body["replayed"] is False
    assert body["data"]["status"] == "archived"
    mock_uow.groups.save_membership.assert_called_once()


def test_archive_group_replay_returns_stored_data(
    api_setup, group, membership, teacher, session
):
    client, mock_uow, _app = api_setup
    mock_uow.sessions.get_by_id.return_value = session
    mock_uow.groups.get_by_id_for_update.return_value = group
    mock_uow.groups.lock_session.return_value = True
    mock_uow.groups.list_memberships.return_value = [membership]

    now_iso = datetime.now(timezone.utc).isoformat()
    existing_record = IdempotencyRecord(
        idempotency_key=IdempotencyKey(
            actor_id=teacher.actor_id,
            operation="archive_classroom_group",
            key="group-archive-replay-001",
        ),
        request_fingerprint=_fingerprint(
            "archive_group",
            group_id=str(group.group_id),
        ),
        result_reference=_result_reference(
            "archive_group",
            group_id=str(group.group_id),
            session_id=str(group.session_id),
            status="archived",
            archived_at=now_iso,
        ),
    )
    mock_uow.idempotency.add_if_absent = lambda record: False
    mock_uow.idempotency.get_by_key.return_value = existing_record

    response = client.post(
        f"/classrooms/groups/{group.group_id}/archive",
        headers={
            "Authorization": "Bearer fake-token",
            "Idempotency-Key": "group-archive-replay-001",
            "Content-Type": "application/json",
        },
    )

    assert response.status_code == 200
    body = response.json()
    assert body["replayed"] is True
    assert body["data"]["status"] == "archived"


# ------------------------------------------------------------------
# Assign student to group
# ------------------------------------------------------------------

def test_assign_student_returns_201(api_setup, group, student, membership, session):
    client, mock_uow, _app = api_setup
    mock_uow.sessions.get_by_id.return_value = session
    mock_uow.groups.get_by_id_for_update.return_value = group
    mock_uow.groups.lock_session.return_value = True
    mock_uow.sessions.get_membership.return_value = membership
    mock_uow.groups.get_active_membership_for_session.return_value = None
    mock_uow.actors.get_by_id.return_value = student

    response = _post(
        client,
        f"/classrooms/groups/{group.group_id}/members",
        {"student_actor_id": str(student.actor_id)},
        "group-assign-001",
    )

    assert response.status_code == 201
    body = response.json()
    assert body["replayed"] is False
    assert body["data"]["group_id"] == str(group.group_id)
    assert body["data"]["student_actor_id"] == str(student.actor_id)
    assert body["data"]["role"] == "member"
    assert body["data"]["status"] == "active"
    mock_uow.groups.add_membership.assert_called_once()


def test_assign_student_replay_returns_stored_membership(
    api_setup, group, student, membership, session, teacher
):
    client, mock_uow, _app = api_setup
    mock_uow.sessions.get_by_id.return_value = session
    mock_uow.groups.get_by_id_for_update.return_value = group
    mock_uow.groups.lock_session.return_value = True
    mock_uow.sessions.get_membership.return_value = membership
    mock_uow.groups.get_active_membership_for_session.return_value = None
    mock_uow.actors.get_by_id.return_value = student

    membership_id = uuid4()
    existing_record = IdempotencyRecord(
        idempotency_key=IdempotencyKey(
            actor_id=teacher.actor_id,
            operation="assign_student_to_group",
            key="group-assign-replay-001",
        ),
        request_fingerprint=_fingerprint(
            "assign_student",
            group_id=str(group.group_id),
            student_actor_id=str(student.actor_id),
        ),
        result_reference=_result_reference(
            "assign_student",
            membership_id=str(membership_id),
            group_id=str(group.group_id),
            session_id=str(group.session_id),
            student_actor_id=str(student.actor_id),
            role="member",
        ),
    )
    mock_uow.idempotency.add_if_absent = lambda record: False
    mock_uow.idempotency.get_by_key.return_value = existing_record

    response = _post(
        client,
        f"/classrooms/groups/{group.group_id}/members",
        {"student_actor_id": str(student.actor_id)},
        "group-assign-replay-001",
    )

    assert response.status_code == 200
    body = response.json()
    assert body["replayed"] is True
    assert body["data"]["membership_id"] == str(membership_id)
    mock_uow.groups.add_membership.assert_not_called()


def test_assign_student_already_in_group_conflict(api_setup, group, student, membership, session):
    client, mock_uow, _app = api_setup
    mock_uow.sessions.get_by_id.return_value = session
    mock_uow.groups.get_by_id_for_update.return_value = group
    mock_uow.groups.lock_session.return_value = True
    mock_uow.sessions.get_membership.return_value = membership
    other_membership = GroupMembership(
        membership_id=uuid4(),
        group_id=uuid4(),
        session_id=session.session_id,
        actor_id=student.actor_id,
        joined_at=datetime.now(timezone.utc),
        role=GroupMemberRole.MEMBER,
        is_active=True,
    )
    mock_uow.groups.get_active_membership_for_session.return_value = other_membership
    mock_uow.actors.get_by_id.return_value = student

    response = _post(
        client,
        f"/classrooms/groups/{group.group_id}/members",
        {"student_actor_id": str(student.actor_id)},
        "group-assign-002",
    )

    assert response.status_code == 409


def test_assign_student_target_not_student_forbidden(
    api_setup, group, teacher, membership, session
):
    client, mock_uow, _app = api_setup
    mock_uow.sessions.get_by_id.return_value = session
    mock_uow.groups.get_by_id_for_update.return_value = group
    mock_uow.groups.lock_session.return_value = True
    mock_uow.sessions.get_membership.return_value = membership
    mock_uow.groups.get_active_membership_for_session.return_value = None
    mock_uow.actors.get_by_id.return_value = teacher

    response = _post(
        client,
        f"/classrooms/groups/{group.group_id}/members",
        {"student_actor_id": str(teacher.actor_id)},
        "group-assign-003",
    )

    assert response.status_code == 403


def test_assign_student_target_not_found(api_setup, group, membership, session):
    client, mock_uow, _app = api_setup
    mock_uow.sessions.get_by_id.return_value = session
    mock_uow.groups.get_by_id_for_update.return_value = group
    mock_uow.groups.lock_session.return_value = True
    mock_uow.sessions.get_membership.return_value = membership
    mock_uow.groups.get_active_membership_for_session.return_value = None
    mock_uow.actors.get_by_id.return_value = None

    response = _post(
        client,
        f"/classrooms/groups/{group.group_id}/members",
        {"student_actor_id": str(uuid4())},
        "group-assign-004",
    )

    assert response.status_code == 404


# ------------------------------------------------------------------
# Remove student from group
# ------------------------------------------------------------------

def test_remove_student_returns_200(api_setup, group, student, membership, session):
    client, mock_uow, _app = api_setup
    mock_uow.sessions.get_by_id.return_value = session
    mock_uow.groups.get_by_id_for_update.return_value = group
    mock_uow.groups.lock_session.return_value = True
    mock_uow.groups.get_membership.return_value = membership

    response = _delete(
        client,
        f"/classrooms/groups/{group.group_id}/members/{student.actor_id}",
        "group-remove-001",
    )

    assert response.status_code == 200
    body = response.json()
    assert body["replayed"] is False
    assert body["data"]["membership_id"] == str(membership.membership_id)
    assert body["data"]["status"] == "inactive"
    mock_uow.groups.save_membership.assert_called_once()


def test_remove_student_replay_returns_stored_data(
    api_setup, group, student, membership, teacher, session
):
    client, mock_uow, _app = api_setup
    mock_uow.sessions.get_by_id.return_value = session
    mock_uow.groups.get_by_id_for_update.return_value = group
    mock_uow.groups.lock_session.return_value = True
    mock_uow.groups.get_membership.return_value = membership

    existing_record = IdempotencyRecord(
        idempotency_key=IdempotencyKey(
            actor_id=teacher.actor_id,
            operation="remove_student_from_group",
            key="group-remove-replay-001",
        ),
        request_fingerprint=_fingerprint(
            "remove_student",
            group_id=str(group.group_id),
            student_actor_id=str(student.actor_id),
        ),
        result_reference=_result_reference(
            "remove_student",
            membership_id=str(membership.membership_id),
            group_id=str(group.group_id),
            session_id=str(group.session_id),
            student_actor_id=str(student.actor_id),
        ),
    )
    mock_uow.idempotency.add_if_absent = lambda record: False
    mock_uow.idempotency.get_by_key.return_value = existing_record

    response = _delete(
        client,
        f"/classrooms/groups/{group.group_id}/members/{student.actor_id}",
        "group-remove-replay-001",
    )

    assert response.status_code == 200
    body = response.json()
    assert body["replayed"] is True
    assert body["data"]["membership_id"] == str(membership.membership_id)
    assert body["data"]["status"] == "inactive"


# ------------------------------------------------------------------
# Appoint group leader
# ------------------------------------------------------------------

def test_appoint_leader_returns_200(api_setup, group, student, membership, session):
    client, mock_uow, _app = api_setup
    mock_uow.sessions.get_by_id.return_value = session
    mock_uow.groups.get_by_id_for_update.return_value = group
    mock_uow.groups.lock_session.return_value = True
    mock_uow.groups.get_membership.return_value = membership
    mock_uow.groups.list_memberships.return_value = [membership]
    mock_uow.actors.get_by_id.return_value = student

    response = client.post(
        f"/classrooms/groups/{group.group_id}/members/{student.actor_id}/leader",
        headers={
            "Authorization": "Bearer fake-token",
            "Idempotency-Key": "group-leader-001",
            "Content-Type": "application/json",
        },
    )

    assert response.status_code == 200
    body = response.json()
    assert body["replayed"] is False
    assert body["data"]["role"] == "leader"
    assert body["data"]["status"] == "active"
    mock_uow.groups.save_membership.assert_called()


def test_appoint_leader_replay_returns_stored_data(
    api_setup, group, student, membership, teacher, session
):
    client, mock_uow, _app = api_setup
    mock_uow.sessions.get_by_id.return_value = session
    mock_uow.groups.get_by_id_for_update.return_value = group
    mock_uow.groups.lock_session.return_value = True
    mock_uow.groups.get_membership.return_value = membership
    mock_uow.groups.list_memberships.return_value = [membership]
    mock_uow.actors.get_by_id.return_value = student

    existing_record = IdempotencyRecord(
        idempotency_key=IdempotencyKey(
            actor_id=teacher.actor_id,
            operation="appoint_group_leader",
            key="group-leader-replay-001",
        ),
        request_fingerprint=_fingerprint(
            "appoint_leader",
            group_id=str(group.group_id),
            student_actor_id=str(student.actor_id),
        ),
        result_reference=_result_reference(
            "appoint_leader",
            membership_id=str(membership.membership_id),
            group_id=str(group.group_id),
            session_id=str(group.session_id),
            student_actor_id=str(student.actor_id),
        ),
    )
    mock_uow.idempotency.add_if_absent = lambda record: False
    mock_uow.idempotency.get_by_key.return_value = existing_record

    response = client.post(
        f"/classrooms/groups/{group.group_id}/members/{student.actor_id}/leader",
        headers={
            "Authorization": "Bearer fake-token",
            "Idempotency-Key": "group-leader-replay-001",
            "Content-Type": "application/json",
        },
    )

    assert response.status_code == 200
    body = response.json()
    assert body["replayed"] is True
    assert body["data"]["membership_id"] == str(membership.membership_id)
    assert body["data"]["role"] == "leader"


# ------------------------------------------------------------------
# Move student between groups
# ------------------------------------------------------------------

def test_move_student_returns_200_moved_true(
    api_setup, group, target_group, student, membership, session
):
    client, mock_uow, _app = api_setup
    mock_uow.sessions.get_by_id.return_value = session
    mock_uow.groups.get_by_id_for_update.side_effect = [group, target_group]
    mock_uow.groups.get_membership.side_effect = [membership, None]
    mock_uow.actors.get_by_id.return_value = student

    response = _post(
        client,
        f"/classrooms/groups/{group.group_id}/members/{student.actor_id}/move",
        {"target_group_id": str(target_group.group_id)},
        "group-move-001",
    )

    assert response.status_code == 200
    body = response.json()
    assert body["replayed"] is False
    assert body["data"]["moved"] is True
    assert body["data"]["group_id"] == str(target_group.group_id)
    mock_uow.groups.save_membership.assert_called()


def test_move_student_replay_returns_stored_outcome(
    api_setup, group, target_group, student, membership, session, teacher
):
    client, mock_uow, _app = api_setup
    mock_uow.sessions.get_by_id.return_value = session
    mock_uow.groups.get_by_id_for_update.side_effect = [group, target_group]
    mock_uow.groups.get_membership.side_effect = [membership, None]
    mock_uow.actors.get_by_id.return_value = student

    new_membership_id = uuid4()
    existing_record = IdempotencyRecord(
        idempotency_key=IdempotencyKey(
            actor_id=teacher.actor_id,
            operation="move_student_between_groups",
            key="group-move-replay-001",
        ),
        request_fingerprint=_fingerprint(
            "move_student",
            source_group_id=str(group.group_id),
            target_group_id=str(target_group.group_id),
            student_actor_id=str(student.actor_id),
        ),
        result_reference=_result_reference(
            "move_student",
            membership_id=str(new_membership_id),
            group_id=str(target_group.group_id),
            session_id=str(group.session_id),
            student_actor_id=str(student.actor_id),
            role="member",
            moved=True,
        ),
    )
    mock_uow.idempotency.add_if_absent = lambda record: False
    mock_uow.idempotency.get_by_key.return_value = existing_record

    response = _post(
        client,
        f"/classrooms/groups/{group.group_id}/members/{student.actor_id}/move",
        {"target_group_id": str(target_group.group_id)},
        "group-move-replay-001",
    )

    assert response.status_code == 200
    body = response.json()
    assert body["replayed"] is True
    assert body["data"]["moved"] is True
    assert body["data"]["membership_id"] == str(new_membership_id)


def test_move_student_already_in_target_moved_false(
    api_setup, group, target_group, student, membership, session
):
    client, mock_uow, _app = api_setup
    mock_uow.sessions.get_by_id.return_value = session
    mock_uow.groups.get_by_id_for_update.side_effect = [group, target_group]
    target_membership = GroupMembership(
        membership_id=uuid4(),
        group_id=target_group.group_id,
        session_id=group.session_id,
        actor_id=student.actor_id,
        joined_at=datetime.now(timezone.utc),
        role=GroupMemberRole.MEMBER,
        is_active=True,
    )
    mock_uow.groups.get_membership.side_effect = [membership, target_membership]
    mock_uow.actors.get_by_id.return_value = student

    response = _post(
        client,
        f"/classrooms/groups/{group.group_id}/members/{student.actor_id}/move",
        {"target_group_id": str(target_group.group_id)},
        "group-move-002",
    )

    assert response.status_code == 200
    body = response.json()
    assert body["replayed"] is False
    assert body["data"]["moved"] is False
    assert body["data"]["membership_id"] == str(target_membership.membership_id)


def test_move_student_replay_moved_false(
    api_setup, group, target_group, student, membership, teacher, session
):
    client, mock_uow, _app = api_setup
    mock_uow.sessions.get_by_id.return_value = session
    mock_uow.groups.get_by_id_for_update.side_effect = [group, target_group]
    target_membership = GroupMembership(
        membership_id=uuid4(),
        group_id=target_group.group_id,
        session_id=group.session_id,
        actor_id=student.actor_id,
        joined_at=datetime.now(timezone.utc),
        role=GroupMemberRole.MEMBER,
        is_active=True,
    )
    mock_uow.groups.get_membership.side_effect = [membership, target_membership]
    mock_uow.actors.get_by_id.return_value = student

    existing_record = IdempotencyRecord(
        idempotency_key=IdempotencyKey(
            actor_id=teacher.actor_id,
            operation="move_student_between_groups",
            key="group-move-replay-002",
        ),
        request_fingerprint=_fingerprint(
            "move_student",
            source_group_id=str(group.group_id),
            target_group_id=str(target_group.group_id),
            student_actor_id=str(student.actor_id),
        ),
        result_reference=_result_reference(
            "move_student",
            membership_id=str(target_membership.membership_id),
            group_id=str(target_group.group_id),
            session_id=str(group.session_id),
            student_actor_id=str(student.actor_id),
            role="member",
            moved=False,
        ),
    )
    mock_uow.idempotency.add_if_absent = lambda record: False
    mock_uow.idempotency.get_by_key.return_value = existing_record

    response = _post(
        client,
        f"/classrooms/groups/{group.group_id}/members/{student.actor_id}/move",
        {"target_group_id": str(target_group.group_id)},
        "group-move-replay-002",
    )

    assert response.status_code == 200
    body = response.json()
    assert body["replayed"] is True
    assert body["data"]["moved"] is False
    assert body["data"]["membership_id"] == str(target_membership.membership_id)


def test_move_student_cross_session_conflict(api_setup, group, student, session):
    client, mock_uow, _app = api_setup
    other_session_id = uuid4()
    target_group = ClassroomGroup(
        group_id=uuid4(),
        session_id=other_session_id,
        name="Group B",
        created_at=datetime.now(timezone.utc),
    )
    mock_uow.sessions.get_by_id.return_value = session
    mock_uow.groups.get_by_id_for_update.side_effect = [group, target_group]

    response = _post(
        client,
        f"/classrooms/groups/{group.group_id}/members/{student.actor_id}/move",
        {"target_group_id": str(target_group.group_id)},
        "group-move-003",
    )

    assert response.status_code == 409


# ------------------------------------------------------------------
# List groups
# ------------------------------------------------------------------

def test_list_groups_returns_groups(api_setup, session, group):
    client, mock_uow, _app = api_setup
    mock_uow.sessions.get_by_id.return_value = session
    mock_uow.groups.list_by_session.return_value = [group]
    mock_uow.groups.list_memberships.return_value = []

    response = client.get(
        f"/classrooms/sessions/{session.session_id}/groups",
        headers={"Authorization": "Bearer fake-token"},
    )

    assert response.status_code == 200
    body = response.json()
    assert len(body["groups"]) == 1
    assert body["groups"][0]["group_id"] == str(group.group_id)
    assert body["groups"][0]["name"] == "Group A"
    assert body["groups"][0]["status"] == "active"


def test_list_groups_non_owner_forbidden(api_setup, session):
    client, mock_uow, app = api_setup

    other = Actor(
        actor_id=uuid4(),
        actor_type=ActorType.TEACHER,
        display_name="Other API Teacher",
    )
    app.dependency_overrides[get_current_actor] = lambda: other

    response = client.get(
        f"/classrooms/sessions/{session.session_id}/groups",
        headers={"Authorization": "Bearer fake-token"},
    )

    assert response.status_code == 403


def test_list_groups_session_not_found(api_setup):
    client, mock_uow, _app = api_setup
    mock_uow.sessions.get_by_id.return_value = None

    response = client.get(
        f"/classrooms/sessions/{uuid4()}/groups",
        headers={"Authorization": "Bearer fake-token"},
    )

    assert response.status_code == 404


# ------------------------------------------------------------------
# Archived groups
# ------------------------------------------------------------------

def _archived(group: ClassroomGroup) -> ClassroomGroup:
    return ClassroomGroup(
        group_id=group.group_id,
        session_id=group.session_id,
        name=group.name,
        created_at=group.created_at,
        status=GroupStatus.ARCHIVED,
        archived_at=datetime.now(timezone.utc),
    )


def test_rename_archived_group_conflict(api_setup, group, session, teacher):
    client, mock_uow, _app = api_setup
    mock_uow.sessions.get_by_id.return_value = session
    mock_uow.groups.get_by_id_for_update.return_value = _archived(group)
    mock_uow.groups.lock_session.return_value = True

    response = _patch(
        client,
        f"/classrooms/groups/{group.group_id}",
        {"name": "Group B"},
        "group-rename-archived-001",
    )

    assert response.status_code == 409
    mock_uow.groups.save.assert_not_called()


def test_assign_archived_group_conflict(
    api_setup, group, student, membership, session, teacher
):
    client, mock_uow, _app = api_setup
    mock_uow.groups.get_by_id_for_update.return_value = _archived(group)
    mock_uow.sessions.get_by_id.return_value = session
    mock_uow.groups.lock_session.return_value = True
    mock_uow.actors.get_by_id.return_value = student
    mock_uow.sessions.get_membership.return_value = membership
    mock_uow.groups.get_active_membership_for_session.return_value = None

    response = _post(
        client,
        f"/classrooms/groups/{group.group_id}/members",
        {"student_actor_id": str(student.actor_id)},
        "group-assign-archived-001",
    )

    assert response.status_code == 409
    mock_uow.groups.add_membership.assert_not_called()


def test_remove_archived_group_conflict(
    api_setup, group, student, membership, session, teacher
):
    client, mock_uow, _app = api_setup
    mock_uow.sessions.get_by_id.return_value = session
    mock_uow.groups.get_by_id_for_update.return_value = _archived(group)
    mock_uow.groups.lock_session.return_value = True
    mock_uow.groups.get_membership.return_value = membership

    response = _delete(
        client,
        f"/classrooms/groups/{group.group_id}/members/{student.actor_id}",
        "group-remove-archived-001",
    )

    assert response.status_code == 409
    mock_uow.groups.save_membership.assert_not_called()


def test_appoint_leader_archived_group_conflict(
    api_setup, group, student, membership, session, teacher
):
    client, mock_uow, _app = api_setup
    mock_uow.sessions.get_by_id.return_value = session
    mock_uow.groups.get_by_id_for_update.return_value = _archived(group)
    mock_uow.groups.lock_session.return_value = True
    mock_uow.actors.get_by_id.return_value = student
    mock_uow.sessions.get_membership.return_value = membership
    mock_uow.groups.get_membership.return_value = membership
    mock_uow.groups.list_memberships.return_value = [membership]

    response = client.post(
        f"/classrooms/groups/{group.group_id}/members/{student.actor_id}/leader",
        headers={
            "Authorization": "Bearer fake-token",
            "Idempotency-Key": "group-leader-archived-001",
            "Content-Type": "application/json",
        },
    )

    assert response.status_code == 409
    mock_uow.groups.save_membership.assert_not_called()


def test_move_from_archived_source_conflict(
    api_setup, group, target_group, student, membership, session, teacher
):
    client, mock_uow, _app = api_setup
    mock_uow.sessions.get_by_id.return_value = session
    mock_uow.groups.get_by_id_for_update.side_effect = [
        _archived(group),
        target_group,
    ]
    mock_uow.groups.lock_session.return_value = True
    mock_uow.actors.get_by_id.return_value = student
    mock_uow.sessions.get_membership.return_value = membership
    mock_uow.groups.get_membership.return_value = membership

    response = _post(
        client,
        f"/classrooms/groups/{group.group_id}/members/{student.actor_id}/move",
        {"target_group_id": str(target_group.group_id)},
        "group-move-source-archived-001",
    )

    assert response.status_code == 409
    mock_uow.groups.save_membership.assert_not_called()


def test_move_into_archived_target_conflict(
    api_setup, group, target_group, student, membership, session, teacher
):
    client, mock_uow, _app = api_setup
    mock_uow.sessions.get_by_id.return_value = session
    mock_uow.groups.get_by_id_for_update.side_effect = [
        group,
        _archived(target_group),
    ]
    mock_uow.groups.lock_session.return_value = True
    mock_uow.actors.get_by_id.return_value = student
    mock_uow.sessions.get_membership.return_value = membership
    mock_uow.groups.get_membership.return_value = membership

    response = _post(
        client,
        f"/classrooms/groups/{group.group_id}/members/{student.actor_id}/move",
        {"target_group_id": str(target_group.group_id)},
        "group-move-target-archived-001",
    )

    assert response.status_code == 409
    mock_uow.groups.save_membership.assert_not_called()


def test_list_groups_includes_archived(api_setup, session, group, target_group):
    client, mock_uow, _app = api_setup
    mock_uow.sessions.get_by_id.return_value = session
    mock_uow.groups.list_by_session.return_value = [
        group,
        _archived(target_group),
    ]
    mock_uow.groups.list_memberships.return_value = []

    response = client.get(
        f"/classrooms/sessions/{session.session_id}/groups",
        headers={"Authorization": "Bearer fake-token"},
    )

    assert response.status_code == 200
    groups = response.json()["groups"]
    assert len(groups) == 2
    statuses = {entry["status"] for entry in groups}
    assert statuses == {"active", "archived"}


def test_rename_replay_after_archive_returns_original_result(
    api_setup, group, teacher, session
):
    client, mock_uow, _app = api_setup
    mock_uow.sessions.get_by_id.return_value = session
    mock_uow.groups.get_by_id_for_update.return_value = _archived(group)

    existing_record = IdempotencyRecord(
        idempotency_key=IdempotencyKey(
            actor_id=teacher.actor_id,
            operation="rename_classroom_group",
            key="group-rename-replay-archived-001",
        ),
        request_fingerprint=_fingerprint(
            "rename_group",
            group_id=str(group.group_id),
            name="Group B",
        ),
        result_reference=_result_reference(
            "rename_group",
            group_id=str(group.group_id),
            session_id=str(group.session_id),
            name="Group B",
            status="active",
        ),
    )
    mock_uow.idempotency.add_if_absent = lambda record: False
    mock_uow.idempotency.get_by_key.return_value = existing_record

    response = _patch(
        client,
        f"/classrooms/groups/{group.group_id}",
        {"name": "Group B"},
        "group-rename-replay-archived-001",
    )

    assert response.status_code == 200
    body = response.json()
    assert body["replayed"] is True
    assert body["data"]["name"] == "Group B"
    mock_uow.groups.save.assert_not_called()


def test_remove_replay_after_archive_returns_original_result(
    api_setup, group, student, membership, teacher, session
):
    client, mock_uow, _app = api_setup
    mock_uow.sessions.get_by_id.return_value = session
    mock_uow.groups.get_by_id_for_update.return_value = _archived(group)
    mock_uow.groups.get_membership.return_value = membership

    existing_record = IdempotencyRecord(
        idempotency_key=IdempotencyKey(
            actor_id=teacher.actor_id,
            operation="remove_student_from_group",
            key="group-remove-replay-archived-001",
        ),
        request_fingerprint=_fingerprint(
            "remove_student",
            group_id=str(group.group_id),
            student_actor_id=str(student.actor_id),
        ),
        result_reference=_result_reference(
            "remove_student",
            membership_id=str(membership.membership_id),
            group_id=str(group.group_id),
            session_id=str(group.session_id),
            student_actor_id=str(student.actor_id),
        ),
    )
    mock_uow.idempotency.add_if_absent = lambda record: False
    mock_uow.idempotency.get_by_key.return_value = existing_record

    response = _delete(
        client,
        f"/classrooms/groups/{group.group_id}/members/{student.actor_id}",
        "group-remove-replay-archived-001",
    )

    assert response.status_code == 200
    body = response.json()
    assert body["replayed"] is True
    assert body["data"]["membership_id"] == str(membership.membership_id)
    assert body["data"]["status"] == "inactive"
    mock_uow.groups.save_membership.assert_not_called()


def test_move_replay_after_archive_returns_original_result(
    api_setup, group, target_group, student, teacher, session
):
    client, mock_uow, _app = api_setup
    mock_uow.sessions.get_by_id.return_value = session
    mock_uow.groups.get_by_id_for_update.side_effect = [
        _archived(group),
        _archived(target_group),
    ]

    new_membership_id = uuid4()
    existing_record = IdempotencyRecord(
        idempotency_key=IdempotencyKey(
            actor_id=teacher.actor_id,
            operation="move_student_between_groups",
            key="group-move-replay-archived-001",
        ),
        request_fingerprint=_fingerprint(
            "move_student",
            source_group_id=str(group.group_id),
            target_group_id=str(target_group.group_id),
            student_actor_id=str(student.actor_id),
        ),
        result_reference=_result_reference(
            "move_student",
            membership_id=str(new_membership_id),
            group_id=str(target_group.group_id),
            session_id=str(group.session_id),
            student_actor_id=str(student.actor_id),
            role="member",
            moved=True,
        ),
    )
    mock_uow.idempotency.add_if_absent = lambda record: False
    mock_uow.idempotency.get_by_key.return_value = existing_record

    response = _post(
        client,
        f"/classrooms/groups/{group.group_id}/members/{student.actor_id}/move",
        {"target_group_id": str(target_group.group_id)},
        "group-move-replay-archived-001",
    )

    assert response.status_code == 200
    body = response.json()
    assert body["replayed"] is True
    assert body["data"]["moved"] is True
    assert body["data"]["membership_id"] == str(new_membership_id)
    mock_uow.groups.save_membership.assert_not_called()


def test_appoint_leader_replay_after_archive_returns_original_result(
    api_setup, group, student, membership, teacher, session
):
    client, mock_uow, _app = api_setup
    mock_uow.sessions.get_by_id.return_value = session
    mock_uow.groups.get_by_id_for_update.return_value = _archived(group)

    existing_record = IdempotencyRecord(
        idempotency_key=IdempotencyKey(
            actor_id=teacher.actor_id,
            operation="appoint_group_leader",
            key="group-leader-replay-archived-001",
        ),
        request_fingerprint=_fingerprint(
            "appoint_leader",
            group_id=str(group.group_id),
            student_actor_id=str(student.actor_id),
        ),
        result_reference=_result_reference(
            "appoint_leader",
            membership_id=str(membership.membership_id),
            group_id=str(group.group_id),
            session_id=str(group.session_id),
            student_actor_id=str(student.actor_id),
        ),
    )
    mock_uow.idempotency.add_if_absent = lambda record: False
    mock_uow.idempotency.get_by_key.return_value = existing_record

    response = client.post(
        f"/classrooms/groups/{group.group_id}/members/{student.actor_id}/leader",
        headers={
            "Authorization": "Bearer fake-token",
            "Idempotency-Key": "group-leader-replay-archived-001",
            "Content-Type": "application/json",
        },
    )

    assert response.status_code == 200
    body = response.json()
    assert body["replayed"] is True
    assert body["data"]["role"] == "leader"
    mock_uow.groups.save_membership.assert_not_called()


def test_archive_already_archived_group_returns_409(
    api_setup, group, session, teacher
):
    client, mock_uow, _app = api_setup
    mock_uow.sessions.get_by_id.return_value = session
    mock_uow.groups.get_by_id_for_update.return_value = _archived(group)
    mock_uow.groups.lock_session.return_value = True

    response = client.post(
        f"/classrooms/groups/{group.group_id}/archive",
        headers={
            "Authorization": "Bearer fake-token",
            "Idempotency-Key": "group-archive-again-001",
            "Content-Type": "application/json",
        },
    )

    assert response.status_code == 409
    mock_uow.groups.save.assert_not_called()


def test_archive_replay_after_archive_returns_original_result(
    api_setup, group, teacher, session
):
    """A retry of a prior archive of the same group returns the stored result."""
    client, mock_uow, _app = api_setup
    mock_uow.sessions.get_by_id.return_value = session
    mock_uow.groups.get_by_id_for_update.return_value = _archived(group)
    mock_uow.groups.lock_session.return_value = True
    mock_uow.groups.list_memberships.return_value = []

    now_iso = datetime.now(timezone.utc).isoformat()
    existing_record = IdempotencyRecord(
        idempotency_key=IdempotencyKey(
            actor_id=teacher.actor_id,
            operation="archive_classroom_group",
            key="group-archive-replay-archived-001",
        ),
        request_fingerprint=_fingerprint(
            "archive_group",
            group_id=str(group.group_id),
        ),
        result_reference=_result_reference(
            "archive_group",
            group_id=str(group.group_id),
            session_id=str(group.session_id),
            status="archived",
            archived_at=now_iso,
        ),
    )
    mock_uow.idempotency.add_if_absent = lambda record: False
    mock_uow.idempotency.get_by_key.return_value = existing_record

    response = client.post(
        f"/classrooms/groups/{group.group_id}/archive",
        headers={
            "Authorization": "Bearer fake-token",
            "Idempotency-Key": "group-archive-replay-archived-001",
            "Content-Type": "application/json",
        },
    )

    assert response.status_code == 200
    body = response.json()
    assert body["replayed"] is True
    assert body["data"]["status"] == "archived"
    mock_uow.groups.save.assert_not_called()


# ------------------------------------------------------------------
# Replay matrix: fresh vs replay x group/session state
# ------------------------------------------------------------------

def test_assign_student_replay_after_archive_returns_original_result(
    api_setup, group, student, membership, teacher, session
):
    client, mock_uow, _app = api_setup
    mock_uow.sessions.get_by_id.return_value = session
    mock_uow.groups.get_by_id_for_update.return_value = _archived(group)
    mock_uow.sessions.get_membership.return_value = membership
    mock_uow.actors.get_by_id.return_value = student
    mock_uow.groups.get_active_membership_for_session.return_value = None

    membership_id = uuid4()
    existing_record = IdempotencyRecord(
        idempotency_key=IdempotencyKey(
            actor_id=teacher.actor_id,
            operation="assign_student_to_group",
            key="group-assign-replay-archived-001",
        ),
        request_fingerprint=_fingerprint(
            "assign_student",
            group_id=str(group.group_id),
            student_actor_id=str(student.actor_id),
        ),
        result_reference=_result_reference(
            "assign_student",
            membership_id=str(membership_id),
            group_id=str(group.group_id),
            session_id=str(group.session_id),
            student_actor_id=str(student.actor_id),
            role="member",
        ),
    )
    mock_uow.idempotency.add_if_absent = lambda record: False
    mock_uow.idempotency.get_by_key.return_value = existing_record

    response = _post(
        client,
        f"/classrooms/groups/{group.group_id}/members",
        {"student_actor_id": str(student.actor_id)},
        "group-assign-replay-archived-001",
    )

    assert response.status_code == 200
    body = response.json()
    assert body["replayed"] is True
    assert body["data"]["membership_id"] == str(membership_id)
    mock_uow.groups.add_membership.assert_not_called()
    mock_uow.groups.save_membership.assert_not_called()


def test_assign_student_closed_session_conflict(
    api_setup, group, student, membership, teacher, session
):
    client, mock_uow, _app = api_setup
    closed_session = ClassroomSession(
        session_id=session.session_id,
        owner_actor_id=teacher.actor_id,
        join_code_hash="dummy-digest",
        created_at=datetime.now(timezone.utc),
        expires_at=datetime.now(timezone.utc) + timedelta(hours=4),
        status=SessionStatus.CLOSED,
    )
    mock_uow.sessions.get_by_id.return_value = closed_session
    mock_uow.groups.get_by_id_for_update.return_value = group
    mock_uow.groups.lock_session.return_value = True
    mock_uow.actors.get_by_id.return_value = student
    mock_uow.sessions.get_membership.return_value = membership
    mock_uow.groups.get_active_membership_for_session.return_value = None

    response = _post(
        client,
        f"/classrooms/groups/{group.group_id}/members",
        {"student_actor_id": str(student.actor_id)},
        "group-assign-closed-session-001",
    )

    assert response.status_code == 409
    mock_uow.groups.add_membership.assert_not_called()


def test_assign_student_not_session_member_conflict(
    api_setup, group, student, membership, session
):
    client, mock_uow, _app = api_setup
    mock_uow.sessions.get_by_id.return_value = session
    mock_uow.groups.get_by_id_for_update.return_value = group
    mock_uow.groups.lock_session.return_value = True
    mock_uow.actors.get_by_id.return_value = student
    mock_uow.sessions.get_membership.return_value = None
    mock_uow.groups.get_active_membership_for_session.return_value = None

    response = _post(
        client,
        f"/classrooms/groups/{group.group_id}/members",
        {"student_actor_id": str(student.actor_id)},
        "group-assign-not-session-member-001",
    )

    assert response.status_code == 409
    mock_uow.groups.add_membership.assert_not_called()


def test_assign_student_fresh_reactivates_same_group_membership(
    api_setup, group, student, membership, session
):
    """Re-assigning into the same group preserves the existing membership
    (role included) instead of creating a duplicate."""
    client, mock_uow, _app = api_setup
    mock_uow.sessions.get_by_id.return_value = session
    mock_uow.groups.get_by_id_for_update.return_value = group
    mock_uow.groups.lock_session.return_value = True
    mock_uow.actors.get_by_id.return_value = student
    mock_uow.sessions.get_membership.return_value = membership
    leader_membership = GroupMembership(
        membership_id=uuid4(),
        group_id=group.group_id,
        session_id=group.session_id,
        actor_id=student.actor_id,
        joined_at=datetime.now(timezone.utc),
        role=GroupMemberRole.LEADER,
        is_active=True,
    )
    mock_uow.groups.get_active_membership_for_session.return_value = (
        leader_membership
    )

    response = _post(
        client,
        f"/classrooms/groups/{group.group_id}/members",
        {"student_actor_id": str(student.actor_id)},
        "group-assign-reactivate-001",
    )

    assert response.status_code == 201
    body = response.json()
    assert body["replayed"] is False
    assert body["data"]["membership_id"] == str(leader_membership.membership_id)
    assert body["data"]["role"] == "leader"
    mock_uow.groups.save_membership.assert_called_once()
    mock_uow.groups.add_membership.assert_not_called()


def test_assign_student_same_key_different_payload_conflict(
    api_setup, group, student, teacher, session
):
    client, mock_uow, _app = api_setup
    other_student = Actor(
        actor_id=uuid4(),
        actor_type=ActorType.STUDENT,
        display_name="Other API Student",
    )
    mock_uow.sessions.get_by_id.return_value = session
    mock_uow.groups.get_by_id_for_update.return_value = group
    mock_uow.groups.lock_session.return_value = True

    existing_record = IdempotencyRecord(
        idempotency_key=IdempotencyKey(
            actor_id=teacher.actor_id,
            operation="assign_student_to_group",
            key="group-assign-conflict-001",
        ),
        request_fingerprint=_fingerprint(
            "assign_student",
            group_id=str(group.group_id),
            student_actor_id=str(student.actor_id),
        ),
        result_reference=_result_reference(
            "assign_student",
            membership_id=str(uuid4()),
            group_id=str(group.group_id),
            session_id=str(group.session_id),
            student_actor_id=str(student.actor_id),
            role="member",
        ),
    )
    mock_uow.idempotency.add_if_absent = lambda record: False
    mock_uow.idempotency.get_by_key.return_value = existing_record

    response = _post(
        client,
        f"/classrooms/groups/{group.group_id}/members",
        {"student_actor_id": str(other_student.actor_id)},
        "group-assign-conflict-001",
    )

    assert response.status_code == 409
    mock_uow.groups.add_membership.assert_not_called()


def test_remove_student_inactive_membership_not_found(
    api_setup, group, student, membership, session
):
    client, mock_uow, _app = api_setup
    mock_uow.sessions.get_by_id.return_value = session
    mock_uow.groups.get_by_id_for_update.return_value = group
    mock_uow.groups.lock_session.return_value = True
    inactive_membership = GroupMembership(
        membership_id=membership.membership_id,
        group_id=membership.group_id,
        session_id=membership.session_id,
        actor_id=student.actor_id,
        joined_at=membership.joined_at,
        role=membership.role,
        is_active=False,
    )
    mock_uow.groups.get_membership.return_value = inactive_membership

    response = _delete(
        client,
        f"/classrooms/groups/{group.group_id}/members/{student.actor_id}",
        "group-remove-inactive-001",
    )

    assert response.status_code == 404
    mock_uow.groups.save_membership.assert_not_called()


def test_appoint_leader_student_not_in_group_not_found(
    api_setup, group, student, membership, session
):
    client, mock_uow, _app = api_setup
    mock_uow.sessions.get_by_id.return_value = session
    mock_uow.groups.get_by_id_for_update.return_value = group
    mock_uow.groups.lock_session.return_value = True
    mock_uow.actors.get_by_id.return_value = student
    mock_uow.sessions.get_membership.return_value = membership
    mock_uow.groups.get_membership.return_value = None

    response = client.post(
        f"/classrooms/groups/{group.group_id}/members/{student.actor_id}/leader",
        headers={
            "Authorization": "Bearer fake-token",
            "Idempotency-Key": "group-leader-not-in-group-001",
            "Content-Type": "application/json",
        },
    )

    assert response.status_code == 404


def test_move_student_fresh_reactivates_target_membership(
    api_setup, group, target_group, student, membership, session
):
    client, mock_uow, _app = api_setup
    mock_uow.sessions.get_by_id.return_value = session
    mock_uow.groups.get_by_id_for_update.side_effect = [group, target_group]
    target_membership = GroupMembership(
        membership_id=uuid4(),
        group_id=target_group.group_id,
        session_id=target_group.session_id,
        actor_id=student.actor_id,
        joined_at=datetime.now(timezone.utc),
        role=GroupMemberRole.MEMBER,
        is_active=False,
    )
    mock_uow.groups.get_membership.side_effect = [membership, target_membership]
    mock_uow.actors.get_by_id.return_value = student
    mock_uow.sessions.get_membership.return_value = membership

    response = _post(
        client,
        f"/classrooms/groups/{group.group_id}/members/{student.actor_id}/move",
        {"target_group_id": str(target_group.group_id)},
        "group-move-reactivate-001",
    )

    assert response.status_code == 200
    body = response.json()
    assert body["replayed"] is False
    assert body["data"]["moved"] is True
    assert body["data"]["membership_id"] == str(target_membership.membership_id)


def test_move_student_not_source_member_not_found(
    api_setup, group, target_group, student, membership, session
):
    client, mock_uow, _app = api_setup
    mock_uow.sessions.get_by_id.return_value = session
    mock_uow.groups.get_by_id_for_update.side_effect = [group, target_group]
    mock_uow.groups.get_membership.side_effect = [None]
    mock_uow.actors.get_by_id.return_value = student
    mock_uow.sessions.get_membership.return_value = membership

    response = _post(
        client,
        f"/classrooms/groups/{group.group_id}/members/{student.actor_id}/move",
        {"target_group_id": str(target_group.group_id)},
        "group-move-not-source-member-001",
    )

    assert response.status_code == 404
    mock_uow.groups.save_membership.assert_not_called()


def test_create_group_same_key_different_name_conflict(
    api_setup, teacher, session
):
    client, mock_uow, _app = api_setup
    mock_uow.sessions.get_by_id.return_value = session
    mock_uow.groups.lock_session.return_value = True
    now_iso = datetime.now(timezone.utc).isoformat()

    existing_record = IdempotencyRecord(
        idempotency_key=IdempotencyKey(
            actor_id=teacher.actor_id,
            operation="create_classroom_group",
            key="group-create-conflict-001",
        ),
        request_fingerprint=_fingerprint(
            "create_group",
            session_id=str(session.session_id),
            name="Group A",
        ),
        result_reference=_result_reference(
            "create_group",
            group_id=str(uuid4()),
            session_id=str(session.session_id),
            name="Group A",
            status="active",
            created_at=now_iso,
        ),
    )
    mock_uow.idempotency.add_if_absent = lambda record: False
    mock_uow.idempotency.get_by_key.return_value = existing_record

    response = _post(
        client,
        f"/classrooms/sessions/{session.session_id}/groups",
        {"name": "Group B"},
        "group-create-conflict-001",
    )

    assert response.status_code == 409
    mock_uow.groups.save.assert_not_called()


def test_rename_group_same_key_different_name_conflict(
    api_setup, group, teacher, session
):
    client, mock_uow, _app = api_setup
    mock_uow.sessions.get_by_id.return_value = session
    mock_uow.groups.get_by_id_for_update.return_value = group
    mock_uow.groups.lock_session.return_value = True

    existing_record = IdempotencyRecord(
        idempotency_key=IdempotencyKey(
            actor_id=teacher.actor_id,
            operation="rename_classroom_group",
            key="group-rename-conflict-001",
        ),
        request_fingerprint=_fingerprint(
            "rename_group",
            group_id=str(group.group_id),
            name="Group A",
        ),
        result_reference=_result_reference(
            "rename_group",
            group_id=str(group.group_id),
            session_id=str(group.session_id),
            name="Group A",
            status="active",
        ),
    )
    mock_uow.idempotency.add_if_absent = lambda record: False
    mock_uow.idempotency.get_by_key.return_value = existing_record

    response = _patch(
        client,
        f"/classrooms/groups/{group.group_id}",
        {"name": "Group B"},
        "group-rename-conflict-001",
    )

    assert response.status_code == 409
    mock_uow.groups.save.assert_not_called()


def test_rename_replay_after_session_closed_returns_original_result(
    api_setup, group, teacher, session
):
    client, mock_uow, _app = api_setup
    closed_session = ClassroomSession(
        session_id=session.session_id,
        owner_actor_id=teacher.actor_id,
        join_code_hash="dummy-digest",
        created_at=datetime.now(timezone.utc),
        expires_at=datetime.now(timezone.utc) + timedelta(hours=4),
        status=SessionStatus.CLOSED,
    )
    mock_uow.sessions.get_by_id.return_value = closed_session
    mock_uow.groups.get_by_id_for_update.return_value = group

    existing_record = IdempotencyRecord(
        idempotency_key=IdempotencyKey(
            actor_id=teacher.actor_id,
            operation="rename_classroom_group",
            key="group-rename-replay-closed-001",
        ),
        request_fingerprint=_fingerprint(
            "rename_group",
            group_id=str(group.group_id),
            name="Group B",
        ),
        result_reference=_result_reference(
            "rename_group",
            group_id=str(group.group_id),
            session_id=str(group.session_id),
            name="Group B",
            status="active",
        ),
    )
    mock_uow.idempotency.add_if_absent = lambda record: False
    mock_uow.idempotency.get_by_key.return_value = existing_record

    response = _patch(
        client,
        f"/classrooms/groups/{group.group_id}",
        {"name": "Group B"},
        "group-rename-replay-closed-001",
    )

    assert response.status_code == 200
    body = response.json()
    assert body["replayed"] is True
    assert body["data"]["name"] == "Group B"
    mock_uow.groups.save.assert_not_called()
