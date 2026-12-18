
from datetime import datetime, timedelta, timezone
from uuid import uuid4

from app.models.identity import Actor, ActorStatus, ActorType
from app.models.classroom import (
    ClassroomSession,
    SessionStatus,
    SessionMembership,
    SessionMemberRole,
    ClassroomGroup,
    GroupStatus,
    GroupMembership,
    GroupMemberRole,
    TeacherReviewGrant,
)
from app.persistence.serializers import (
    actor_to_record,
    actor_from_record,
    session_to_record,
    session_from_record,
    session_membership_to_record,
    session_membership_from_record,
    group_to_record,
    group_from_record,
    group_membership_to_record,
    group_membership_from_record,
    review_grant_to_record,
    review_grant_from_record,
)


def test_actor_round_trip():
    actor = Actor(
        actor_id=uuid4(),
        actor_type=list(ActorType)[0],
        display_name="Test Actor",
        status=ActorStatus.ACTIVE,
        user_id=uuid4(),
    )

    record = actor_to_record(actor)
    restored = actor_from_record(record)

    assert restored == actor


def test_session_round_trip():
    now = datetime.now(timezone.utc)

    session = ClassroomSession(
        session_id=uuid4(),
        owner_actor_id=uuid4(),
        join_code_hash="test-hash",
        created_at=now,
        expires_at=now + timedelta(hours=2),
        status=SessionStatus.ACTIVE,
        closed_at=None,
    )

    record = session_to_record(session)
    restored = session_from_record(record)

    assert restored == session


def test_session_membership_round_trip():
    membership = SessionMembership(
        membership_id=uuid4(),
        session_id=uuid4(),
        actor_id=uuid4(),
        joined_at=datetime.now(timezone.utc),
        role=SessionMemberRole.PARTICIPANT,
        is_active=True,
    )

    record = session_membership_to_record(membership)
    restored = session_membership_from_record(record)

    assert restored == membership


def test_group_round_trip():
    group = ClassroomGroup(
        group_id=uuid4(),
        session_id=uuid4(),
        name="Group Alpha",
        created_at=datetime.now(timezone.utc),
        status=GroupStatus.ACTIVE,
        archived_at=None,
    )

    record = group_to_record(group)
    restored = group_from_record(record)

    assert restored == group


def test_group_membership_round_trip():
    membership = GroupMembership(
        membership_id=uuid4(),
        group_id=uuid4(),
        session_id=uuid4(),
        actor_id=uuid4(),
        joined_at=datetime.now(timezone.utc),
        role=GroupMemberRole.MEMBER,
        is_active=True,
    )

    record = group_membership_to_record(membership)
    restored = group_membership_from_record(record)

    assert restored == membership


def test_review_grant_round_trip():
    grant = TeacherReviewGrant(
        grant_id=uuid4(),
        teacher_actor_id=uuid4(),
        session_id=uuid4(),
        granted_at=datetime.now(timezone.utc),
        experiment_id=uuid4(),
        revoked_at=None,
    )

    record = review_grant_to_record(grant)
    restored = review_grant_from_record(record)

    assert restored == grant
