from dataclasses import FrozenInstanceError
from datetime import datetime, timedelta, timezone
from uuid import UUID, uuid4

import pytest

from app.models.classroom import (
    ClassroomGroup,
    ClassroomSession,
    GroupMemberRole,
    GroupMembership,
    GroupStatus,
    SessionMemberRole,
    SessionMembership,
    SessionStatus,
    TeacherReviewGrant,
)


NOW = datetime(2030, 1, 1, 12, 0, tzinfo=timezone.utc)


def make_session(**overrides):
    values = {
        "session_id": uuid4(),
        "owner_actor_id": uuid4(),
        "join_code_hash": "a" * 64,
        "created_at": NOW,
        "expires_at": NOW + timedelta(hours=1),
    }
    values.update(overrides)
    return ClassroomSession(**values)


def make_session_membership(**overrides):
    values = {
        "membership_id": uuid4(),
        "session_id": uuid4(),
        "actor_id": uuid4(),
        "joined_at": NOW,
    }
    values.update(overrides)
    return SessionMembership(**values)


def make_group(**overrides):
    values = {
        "group_id": uuid4(),
        "session_id": uuid4(),
        "name": "Group A",
        "created_at": NOW,
    }
    values.update(overrides)
    return ClassroomGroup(**values)


def make_group_membership(**overrides):
    values = {
        "membership_id": uuid4(),
        "group_id": uuid4(),
        "session_id": uuid4(),
        "actor_id": uuid4(),
        "joined_at": NOW,
    }
    values.update(overrides)
    return GroupMembership(**values)


def make_grant(**overrides):
    values = {
        "grant_id": uuid4(),
        "teacher_actor_id": uuid4(),
        "session_id": uuid4(),
        "granted_at": NOW,
    }
    values.update(overrides)
    return TeacherReviewGrant(**values)


class TestClassroomSession:
    def test_defaults_to_active(self):
        session = make_session()

        assert session.status is SessionStatus.ACTIVE
        assert session.closed_at is None

    def test_active_session_is_joinable_before_expiration(self):
        session = make_session()

        assert session.is_joinable(NOW + timedelta(minutes=30)) is True
        assert session.is_expired(NOW + timedelta(minutes=30)) is False

    def test_closed_session_cannot_be_joined(self):
        session = make_session(
            status=SessionStatus.CLOSED,
            closed_at=NOW + timedelta(minutes=5),
        )

        assert session.is_joinable(NOW + timedelta(minutes=10)) is False

    def test_status_expired_session_cannot_be_joined(self):
        session = make_session(status=SessionStatus.EXPIRED)

        assert session.is_joinable(NOW) is False

    def test_expiration_boundary_is_already_expired(self):
        session = make_session()

        assert session.is_joinable(session.expires_at) is False
        assert (
            session.is_joinable(
                session.expires_at - timedelta(microseconds=1)
            )
            is True
        )

    def test_active_session_past_expiration_is_not_joinable(self):
        session = make_session()

        assert session.is_expired(NOW + timedelta(hours=2)) is True
        assert session.is_joinable(NOW + timedelta(hours=2)) is False

    @pytest.mark.parametrize(
        "field",
        ["created_at", "expires_at"],
    )
    def test_naive_required_datetime_is_rejected(self, field):
        values = {
            "created_at": NOW,
            "expires_at": NOW + timedelta(hours=1),
        }
        values[field] = datetime(2030, 1, 1, 12, 0)

        with pytest.raises(ValueError, match=field):
            make_session(**values)

    def test_naive_closed_at_is_rejected(self):
        with pytest.raises(ValueError, match="closed_at"):
            make_session(closed_at=datetime(2030, 1, 1, 13, 0))

    def test_expiration_must_follow_creation(self):
        with pytest.raises(ValueError, match="expires_at"):
            make_session(expires_at=NOW)

    def test_closed_at_cannot_precede_creation(self):
        with pytest.raises(ValueError, match="closed_at"):
            make_session(
                status=SessionStatus.CLOSED,
                closed_at=NOW - timedelta(seconds=1),
            )

    @pytest.mark.parametrize(
        "value", [None, "not-a-uuid", 123, True]
    )
    def test_invalid_session_id_is_rejected(self, value):
        with pytest.raises(ValueError, match="session_id"):
            make_session(session_id=value)

    @pytest.mark.parametrize(
        "value", [None, "not-a-uuid", 123, True]
    )
    def test_invalid_owner_actor_id_is_rejected(self, value):
        with pytest.raises(ValueError, match="owner_actor_id"):
            make_session(owner_actor_id=value)

    @pytest.mark.parametrize("value", ["", "   ", None, 123])
    def test_invalid_join_code_hash_is_rejected(self, value):
        with pytest.raises(ValueError, match="join_code_hash"):
            make_session(join_code_hash=value)

    def test_invalid_status_is_rejected(self):
        with pytest.raises(ValueError, match="status"):
            make_session(status="bogus")

    def test_naive_now_is_rejected(self):
        session = make_session()

        with pytest.raises(ValueError, match="now"):
            session.is_joinable(datetime(2030, 1, 1, 12, 0))

    def test_session_is_immutable(self):
        session = make_session()

        with pytest.raises(FrozenInstanceError):
            session.status = SessionStatus.CLOSED


class TestSessionMembership:
    def test_valid_membership(self):
        membership = make_session_membership()

        assert isinstance(membership.membership_id, UUID)
        assert membership.role is SessionMemberRole.PARTICIPANT
        assert membership.is_active is True

    @pytest.mark.parametrize(
        "role",
        [SessionMemberRole.OWNER, SessionMemberRole.PARTICIPANT],
    )
    def test_roles_are_preserved(self, role):
        membership = make_session_membership(role=role)

        assert membership.role is role

    def test_invalid_role_is_rejected(self):
        with pytest.raises(ValueError, match="role"):
            make_session_membership(role="leader")

    @pytest.mark.parametrize(
        "field", ["membership_id", "session_id", "actor_id"]
    )
    def test_invalid_identifiers_are_rejected(self, field):
        with pytest.raises(ValueError, match=field):
            make_session_membership(**{field: "not-a-uuid"})

    def test_naive_joined_at_is_rejected(self):
        with pytest.raises(ValueError, match="joined_at"):
            make_session_membership(joined_at=datetime(2030, 1, 1, 12, 0))

    @pytest.mark.parametrize("value", [1, 0, "true", None])
    def test_non_bool_is_active_is_rejected(self, value):
        with pytest.raises(ValueError, match="is_active"):
            make_session_membership(is_active=value)

    def test_membership_is_immutable(self):
        membership = make_session_membership()

        with pytest.raises(FrozenInstanceError):
            membership.role = SessionMemberRole.OWNER


class TestClassroomGroup:
    def test_valid_group(self):
        session_id = uuid4()
        group = make_group(session_id=session_id, name="  Group A  ")

        assert group.session_id == session_id
        assert group.name == "Group A"
        assert group.status is GroupStatus.ACTIVE
        assert group.accepts_new_members() is True

    def test_archived_group_does_not_accept_new_members(self):
        group = make_group(
            status=GroupStatus.ARCHIVED,
            archived_at=NOW + timedelta(hours=1),
        )

        assert group.accepts_new_members() is False

    @pytest.mark.parametrize("value", ["", "   ", None, 123])
    def test_invalid_name_is_rejected(self, value):
        with pytest.raises(ValueError, match="name"):
            make_group(name=value)

    @pytest.mark.parametrize("field", ["group_id", "session_id"])
    def test_invalid_group_identifiers_are_rejected(self, field):
        with pytest.raises(ValueError, match=field):
            make_group(**{field: "not-a-uuid"})

    def test_naive_created_at_is_rejected(self):
        with pytest.raises(ValueError, match="created_at"):
            make_group(created_at=datetime(2030, 1, 1, 12, 0))

    def test_naive_archived_at_is_rejected(self):
        with pytest.raises(ValueError, match="archived_at"):
            make_group(archived_at=datetime(2030, 1, 1, 13, 0))

    def test_archived_at_cannot_precede_creation(self):
        with pytest.raises(ValueError, match="archived_at"):
            make_group(archived_at=NOW - timedelta(seconds=1))

    def test_invalid_status_is_rejected(self):
        with pytest.raises(ValueError, match="status"):
            make_group(status="deleted")


class TestGroupMembership:
    def test_valid_membership_defaults_to_member(self):
        membership = make_group_membership()

        assert membership.role is GroupMemberRole.MEMBER
        assert membership.is_active is True

    @pytest.mark.parametrize(
        "role", [GroupMemberRole.LEADER, GroupMemberRole.MEMBER]
    )
    def test_roles_are_preserved(self, role):
        membership = make_group_membership(role=role)

        assert membership.role is role

    def test_invalid_role_is_rejected(self):
        with pytest.raises(ValueError, match="role"):
            make_group_membership(role="owner")

    @pytest.mark.parametrize(
        "field", ["membership_id", "group_id", "actor_id"]
    )
    def test_invalid_identifiers_are_rejected(self, field):
        with pytest.raises(ValueError, match=field):
            make_group_membership(**{field: "not-a-uuid"})

    def test_naive_joined_at_is_rejected(self):
        with pytest.raises(ValueError, match="joined_at"):
            make_group_membership(joined_at=datetime(2030, 1, 1, 12, 0))

    @pytest.mark.parametrize("value", [1, 0, "false", None])
    def test_non_bool_is_active_is_rejected(self, value):
        with pytest.raises(ValueError, match="is_active"):
            make_group_membership(is_active=value)

    def test_membership_is_immutable(self):
        membership = make_group_membership()

        with pytest.raises(FrozenInstanceError):
            membership.role = GroupMemberRole.LEADER


class TestTeacherReviewGrant:
    def test_session_wide_grant(self):
        grant = make_grant()

        assert grant.experiment_id is None
        assert grant.is_active() is True

    def test_experiment_scoped_grant(self):
        experiment_id = uuid4()
        grant = make_grant(experiment_id=experiment_id)

        assert grant.experiment_id == experiment_id

    def test_revoked_grant_is_inactive(self):
        grant = make_grant(revoked_at=NOW + timedelta(minutes=5))

        assert grant.is_active() is False

    @pytest.mark.parametrize(
        "field", ["grant_id", "teacher_actor_id", "session_id"]
    )
    def test_invalid_identifiers_are_rejected(self, field):
        with pytest.raises(ValueError, match=field):
            make_grant(**{field: "not-a-uuid"})

    def test_invalid_experiment_id_is_rejected(self):
        with pytest.raises(ValueError, match="experiment_id"):
            make_grant(experiment_id="not-a-uuid")

    def test_naive_granted_at_is_rejected(self):
        with pytest.raises(ValueError, match="granted_at"):
            make_grant(granted_at=datetime(2030, 1, 1, 12, 0))

    def test_naive_revoked_at_is_rejected(self):
        with pytest.raises(ValueError, match="revoked_at"):
            make_grant(revoked_at=datetime(2030, 1, 1, 13, 0))

    def test_revoked_at_cannot_precede_granted_at(self):
        with pytest.raises(ValueError, match="revoked_at"):
            make_grant(revoked_at=NOW - timedelta(seconds=1))

    def test_grant_is_immutable(self):
        grant = make_grant()

        with pytest.raises(FrozenInstanceError):
            grant.experiment_id = uuid4()
