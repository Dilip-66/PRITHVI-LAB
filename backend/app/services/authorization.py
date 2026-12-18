"""Domain authorization policies for PRITHVI LAB.

These policies are pure business rules. They are not authentication and
do not replace database row-level security. Callers remain responsible for
loading authoritative actor, session, membership, and grant records.
"""

from datetime import datetime
from uuid import UUID

from app.models.classroom import (
    ClassroomGroup,
    ClassroomSession,
    GroupMembership,
    GroupStatus,
    SessionStatus,
    TeacherReviewGrant,
)
from app.models.identity import Actor, ActorStatus, ActorType


def can_manage_session(
    actor: Actor,
    session: ClassroomSession,
) -> bool:
    """Only an owning, active actor may manage a non-terminal session."""
    return (
        actor.status is ActorStatus.ACTIVE
        and actor.actor_id == session.owner_actor_id
        and session.status
        in (SessionStatus.DRAFT, SessionStatus.ACTIVE, SessionStatus.PAUSED)
    )


def can_join_session(
    actor: Actor,
    session: ClassroomSession,
    *,
    now: datetime | None = None,
) -> bool:
    """Only an active actor may join a joinable session."""
    return (
        actor.status is ActorStatus.ACTIVE
        and session.is_joinable(now)
    )


def can_create_group(
    actor: Actor,
    session: ClassroomSession,
) -> bool:
    """Only an authorized session manager may create groups."""
    return can_manage_session(actor, session)


def is_active_group_member(
    actor: Actor,
    group: ClassroomGroup,
    membership: GroupMembership,
) -> bool:
    """An active member requires an active actor, active group, and active
    membership in that exact group. Session ownership is irrelevant here."""
    return (
        actor.status is ActorStatus.ACTIVE
        and group.status is GroupStatus.ACTIVE
        and membership.is_active
        and membership.group_id == group.group_id
        and membership.actor_id == actor.actor_id
    )


def can_review_experiment(
    actor: Actor,
    grant: TeacherReviewGrant,
    *,
    session_id: UUID,
    experiment_id: UUID | None = None,
) -> bool:
    """Check an explicit, scoped teacher-review grant.

    An active teacher actor may review only when the grant names that
    teacher, targets the requested session, is not revoked, and covers the
    requested experiment. A session-wide grant (``experiment_id is None``)
    covers every experiment in its session, but nothing outside it.
    Session ownership alone never authorizes review.
    """
    if actor.status is not ActorStatus.ACTIVE:
        return False

    if actor.actor_type is not ActorType.TEACHER:
        return False

    if not grant.is_active():
        return False

    if grant.teacher_actor_id != actor.actor_id:
        return False

    if grant.session_id != session_id:
        return False

    if (
        grant.experiment_id is not None
        and grant.experiment_id != experiment_id
    ):
        return False

    return True
