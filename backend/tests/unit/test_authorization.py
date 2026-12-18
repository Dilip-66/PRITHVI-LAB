from datetime import datetime, timedelta, timezone
from uuid import uuid4

import pytest

from app.models.classroom import (
    ClassroomGroup,
    ClassroomSession,
    GroupMemberRole,
    GroupMembership,
    GroupStatus,
    SessionStatus,
    TeacherReviewGrant,
)
from app.models.identity import Actor, ActorStatus, ActorType
from app.services.authorization import (
    can_create_group,
    can_join_session,
    can_manage_session,
    can_review_experiment,
    is_active_group_member,
)


NOW = datetime(2030, 1, 1, 12, 0, tzinfo=timezone.utc)


def make_actor(
    actor_type=ActorType.TEACHER,
    status=ActorStatus.ACTIVE,
):
    return Actor(
        actor_id=uuid4(),
        actor_type=actor_type,
        display_name=f"{actor_type.value}-{status.value}",
        status=status,
    )


def make_session(
    owner,
    status=SessionStatus.ACTIVE,
    expires_at=None,
):
    return ClassroomSession(
        session_id=uuid4(),
        owner_actor_id=owner.actor_id,
        join_code_hash="a" * 64,
        created_at=NOW,
        expires_at=expires_at or (NOW + timedelta(hours=1)),
        status=status,
    )


def make_group(session, status=GroupStatus.ACTIVE):
    return ClassroomGroup(
        group_id=uuid4(),
        session_id=session.session_id,
        name="Group A",
        created_at=NOW,
        status=status,
    )


def make_group_membership(
    group,
    actor,
    role=GroupMemberRole.MEMBER,
    is_active=True,
):
    return GroupMembership(
        membership_id=uuid4(),
        group_id=group.group_id,
        session_id=group.session_id,
        actor_id=actor.actor_id,
        joined_at=NOW,
        role=role,
        is_active=is_active,
    )


def make_grant(
    teacher,
    session,
    experiment_id=None,
    revoked_at=None,
):
    return TeacherReviewGrant(
        grant_id=uuid4(),
        teacher_actor_id=teacher.actor_id,
        session_id=session.session_id,
        granted_at=NOW,
        experiment_id=experiment_id,
        revoked_at=revoked_at,
    )


class TestSessionManagement:
    def test_active_owner_can_manage(self):
        owner = make_actor()
        session = make_session(owner)

        assert can_manage_session(owner, session) is True

    def test_non_owner_cannot_manage(self):
        owner = make_actor()
        participant = make_actor(actor_type=ActorType.STUDENT)
        session = make_session(owner)

        assert can_manage_session(participant, session) is False

    @pytest.mark.parametrize(
        "status",
        [ActorStatus.SUSPENDED, ActorStatus.DEACTIVATED],
    )
    def test_inactive_owner_cannot_manage(self, status):
        owner = make_actor(status=status)
        session = make_session(owner)

        assert can_manage_session(owner, session) is False

    @pytest.mark.parametrize(
        "status",
        [SessionStatus.CLOSED, SessionStatus.EXPIRED],
    )
    def test_owner_cannot_manage_inactive_session(self, status):
        owner = make_actor()
        session = make_session(owner, status=status)

        assert can_manage_session(owner, session) is False


class TestSessionJoining:
    def test_active_actor_can_join_active_session(self):
        owner = make_actor()
        student = make_actor(actor_type=ActorType.STUDENT)
        session = make_session(owner)

        assert can_join_session(student, session, now=NOW) is True

    @pytest.mark.parametrize(
        "session_status",
        [SessionStatus.CLOSED, SessionStatus.EXPIRED],
    )
    def test_non_active_session_cannot_be_joined(self, session_status):
        owner = make_actor()
        student = make_actor(actor_type=ActorType.STUDENT)
        session = make_session(owner, status=session_status)

        assert can_join_session(student, session, now=NOW) is False

    def test_expired_active_session_cannot_be_joined(self):
        owner = make_actor()
        student = make_actor(actor_type=ActorType.STUDENT)
        session = make_session(owner)

        assert (
            can_join_session(
                student, session, now=session.expires_at
            )
            is False
        )

    @pytest.mark.parametrize(
        "status",
        [ActorStatus.SUSPENDED, ActorStatus.DEACTIVATED],
    )
    def test_inactive_actor_cannot_join(self, status):
        owner = make_actor()
        student = make_actor(actor_type=ActorType.STUDENT, status=status)
        session = make_session(owner)

        assert can_join_session(student, session, now=NOW) is False

    def test_guest_can_join_active_session(self):
        owner = make_actor()
        guest = make_actor(actor_type=ActorType.GUEST)
        session = make_session(owner)

        assert can_join_session(guest, session, now=NOW) is True


class TestGroupCreation:
    def test_active_owner_can_create_group(self):
        owner = make_actor()
        session = make_session(owner)

        assert can_create_group(owner, session) is True

    def test_participant_cannot_create_group(self):
        owner = make_actor()
        participant = make_actor(actor_type=ActorType.STUDENT)
        session = make_session(owner)

        assert can_create_group(participant, session) is False

    def test_suspended_owner_cannot_create_group(self):
        owner = make_actor(status=ActorStatus.SUSPENDED)
        session = make_session(owner)

        assert can_create_group(owner, session) is False

    def test_non_owner_teacher_cannot_create_group(self):
        owner = make_actor()
        other_teacher = make_actor()
        session = make_session(owner)

        assert can_create_group(other_teacher, session) is False


class TestGroupMembership:
    @pytest.mark.parametrize(
        "role", [GroupMemberRole.LEADER, GroupMemberRole.MEMBER]
    )
    def test_active_role_member_is_active(self, role):
        owner = make_actor()
        session = make_session(owner)
        group = make_group(session)
        student = make_actor(actor_type=ActorType.STUDENT)
        membership = make_group_membership(group, student, role=role)

        assert is_active_group_member(
            student, group, membership
        ) is True

    def test_inactive_membership_is_not_active(self):
        owner = make_actor()
        session = make_session(owner)
        group = make_group(session)
        student = make_actor(actor_type=ActorType.STUDENT)
        membership = make_group_membership(
            group, student, is_active=False
        )

        assert is_active_group_member(
            student, group, membership
        ) is False

    def test_archived_group_has_no_active_members(self):
        owner = make_actor()
        session = make_session(owner)
        group = make_group(session, status=GroupStatus.ARCHIVED)
        student = make_actor(actor_type=ActorType.STUDENT)
        membership = make_group_membership(group, student)

        assert is_active_group_member(
            student, group, membership
        ) is False

    def test_membership_is_isolated_to_its_group(self):
        owner = make_actor()
        session = make_session(owner)
        group_a = make_group(session)
        group_b = make_group(session)
        student = make_actor(actor_type=ActorType.STUDENT)
        membership = make_group_membership(group_a, student)

        assert is_active_group_member(
            student, group_b, membership
        ) is False

    def test_membership_for_another_actor_is_rejected(self):
        owner = make_actor()
        session = make_session(owner)
        group = make_group(session)
        student = make_actor(actor_type=ActorType.STUDENT)
        other_student = make_actor(actor_type=ActorType.STUDENT)
        membership = make_group_membership(group, other_student)

        assert is_active_group_member(
            student, group, membership
        ) is False

    def test_suspended_actor_is_not_active_member(self):
        owner = make_actor()
        session = make_session(owner)
        group = make_group(session)
        student = make_actor(
            actor_type=ActorType.STUDENT,
            status=ActorStatus.SUSPENDED,
        )
        membership = make_group_membership(group, student)

        assert is_active_group_member(
            student, group, membership
        ) is False

    def test_session_ownership_does_not_create_group_membership(self):
        owner = make_actor()
        session = make_session(owner)
        group = make_group(session)
        student = make_actor(actor_type=ActorType.STUDENT)
        student_membership = make_group_membership(group, student)

        assert is_active_group_member(
            owner, group, student_membership
        ) is False


class TestTeacherReview:
    def test_explicit_grant_permits_its_experiment(self):
        owner = make_actor()
        reviewer = make_actor()
        session = make_session(owner)
        experiment_id = uuid4()
        grant = make_grant(reviewer, session, experiment_id)

        assert can_review_experiment(
            reviewer,
            grant,
            session_id=session.session_id,
            experiment_id=experiment_id,
        ) is True

    def test_grant_does_not_permit_another_experiment(self):
        owner = make_actor()
        reviewer = make_actor()
        session = make_session(owner)
        grant = make_grant(reviewer, session, uuid4())

        assert can_review_experiment(
            reviewer,
            grant,
            session_id=session.session_id,
            experiment_id=uuid4(),
        ) is False

    def test_session_wide_grant_covers_any_experiment_in_session(self):
        owner = make_actor()
        reviewer = make_actor()
        session = make_session(owner)
        grant = make_grant(reviewer, session)

        assert can_review_experiment(
            reviewer,
            grant,
            session_id=session.session_id,
            experiment_id=uuid4(),
        ) is True

    def test_grant_does_not_permit_another_session(self):
        owner = make_actor()
        reviewer = make_actor()
        session = make_session(owner)
        other_session = make_session(owner)
        grant = make_grant(reviewer, session)

        assert can_review_experiment(
            reviewer,
            grant,
            session_id=other_session.session_id,
            experiment_id=uuid4(),
        ) is False

    def test_session_ownership_does_not_grant_review(self):
        owner = make_actor()
        session = make_session(owner)
        grant_for_another_teacher = make_grant(make_actor(), session)

        assert can_review_experiment(
            owner,
            grant_for_another_teacher,
            session_id=session.session_id,
            experiment_id=uuid4(),
        ) is False

    def test_revoked_grant_is_rejected(self):
        owner = make_actor()
        reviewer = make_actor()
        session = make_session(owner)
        grant = make_grant(
            reviewer,
            session,
            revoked_at=NOW + timedelta(minutes=5),
        )

        assert can_review_experiment(
            reviewer,
            grant,
            session_id=session.session_id,
            experiment_id=uuid4(),
        ) is False

    def test_non_teacher_cannot_review_even_with_grant(self):
        owner = make_actor()
        student = make_actor(actor_type=ActorType.STUDENT)
        session = make_session(owner)
        grant = make_grant(student, session)

        assert can_review_experiment(
            student,
            grant,
            session_id=session.session_id,
            experiment_id=uuid4(),
        ) is False

    def test_suspended_teacher_cannot_review(self):
        owner = make_actor()
        reviewer = make_actor(status=ActorStatus.SUSPENDED)
        session = make_session(owner)
        grant = make_grant(reviewer, session)

        assert can_review_experiment(
            reviewer,
            grant,
            session_id=session.session_id,
            experiment_id=uuid4(),
        ) is False

    def test_grant_for_another_teacher_is_rejected(self):
        owner = make_actor()
        reviewer = make_actor()
        session = make_session(owner)
        grant = make_grant(make_actor(), session)

        assert can_review_experiment(
            reviewer,
            grant,
            session_id=session.session_id,
            experiment_id=uuid4(),
        ) is False

    def test_scoped_grant_rejects_unscoped_request(self):
        owner = make_actor()
        reviewer = make_actor()
        session = make_session(owner)
        grant = make_grant(reviewer, session, uuid4())

        assert can_review_experiment(
            reviewer,
            grant,
            session_id=session.session_id,
            experiment_id=None,
        ) is False
