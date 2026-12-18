"""Shared helpers for investigation session services.

Progress is always derived from real, persisted evidence (attempt
status, prediction, simulation provenance, trials, explanation,
reviews). No metric is fabricated or estimated.
"""

from uuid import UUID

from app.core.domain_errors import (
    NotFoundError,
    PermissionDeniedError,
)
from app.models.classroom import (
    ClassroomGroup,
    GroupMembership,
    GroupMemberRole,
    GroupStatus,
)
from app.models.experiment import Experiment, ExperimentStatus
from app.models.identity import Actor, ActorStatus, ActorType
from app.models.investigation import InvestigationSession
from app.schemas.investigation import (
    GroupMemberView,
    GroupProgressView,
    InvestigationGroupView,
    RecentInvestigationView,
)


def require_teacher(actor: Actor) -> None:
    if actor.actor_type is not ActorType.TEACHER:
        raise PermissionDeniedError(
            "A teacher account is required for this operation."
        )
    if actor.status is not ActorStatus.ACTIVE:
        raise PermissionDeniedError("This teacher account is not active.")


def require_owned_session(
    unit_of_work,
    session_id: UUID,
    actor: Actor,
    *,
    for_update: bool = False,
) -> InvestigationSession:
    """Load an investigation session and require its owning teacher."""
    require_teacher(actor)

    session = unit_of_work.investigation.get_investigation_session(
        session_id,
        for_update=for_update,
    )

    if session is None:
        raise NotFoundError("The investigation session does not exist.")

    if session.owner_actor_id != actor.actor_id:
        raise PermissionDeniedError(
            "You do not have access to this investigation."
        )

    return session


def ensure_session_membership(
    unit_of_work,
    session_id: UUID,
    actor_id: UUID,
    now,
) -> None:
    """Idempotently enrol an actor as a session participant."""
    from uuid import uuid4

    from app.models.classroom import SessionMembership, SessionMemberRole

    unit_of_work.sessions.add_membership(
        SessionMembership(
            membership_id=uuid4(),
            session_id=session_id,
            actor_id=actor_id,
            joined_at=now,
            role=SessionMemberRole.PARTICIPANT,
            is_active=True,
        )
    )


def evidence_stage(experiment: Experiment | None) -> str:
    """Derive the human-readable progress stage from real evidence."""
    if experiment is None:
        return "not_started"

    if experiment.status is ExperimentStatus.SUBMITTED:
        return "submitted"

    if experiment.status is ExperimentStatus.REVIEWED:
        return "reviewed"

    if experiment.explanation:
        return "explanation_completed"

    if experiment.trials:
        return "measurements_recorded"

    if experiment.simulation is not None:
        return "virtual_completed"

    if experiment.prediction is not None:
        return "prediction_completed"

    return "started"


def attempt_id(experiment: Experiment | None) -> UUID | None:
    return experiment.experiment_id if experiment is not None else None


def attempt_status(experiment: Experiment | None) -> str:
    if experiment is None:
        return "not_started"
    return experiment.status.value


def latest_review(unit_of_work, experiment_id: UUID):
    reviews = unit_of_work.teacher_reviews.list_by_experiment(experiment_id)
    return reviews[0] if reviews else None


def group_member_views(
    unit_of_work,
    group: ClassroomGroup,
    role_map: dict[UUID, str],
) -> list[GroupMemberView]:
    memberships = unit_of_work.groups.list_memberships(group.group_id)
    views: list[GroupMemberView] = []

    for membership in memberships:
        if not membership.is_active:
            continue
        member = unit_of_work.actors.get_by_id(membership.actor_id)
        display_name = (
            member.display_name
            if member is not None
            else f"Student {str(membership.actor_id)[:8]}"
        )
        views.append(
            GroupMemberView(
                actor_id=membership.actor_id,
                display_name=display_name,
                is_leader=membership.role is GroupMemberRole.LEADER,
                role=role_map.get(membership.actor_id),
            )
        )

    # Stable alphabetical order keeps the roster deterministic.
    views.sort(key=lambda view: view.display_name.lower())
    return views


def build_group_view(
    unit_of_work,
    session_id: UUID,
    group: ClassroomGroup,
    role_map: dict[UUID, str],
) -> InvestigationGroupView:
    experiment = unit_of_work.investigation.get_latest_experiment_by_group(
        session_id,
        group.group_id,
    )
    members = group_member_views(unit_of_work, group, role_map)

    return InvestigationGroupView(
        group_id=group.group_id,
        name=group.name,
        status=group.status.value,
        member_count=len(members),
        members=members,
        attempt_id=attempt_id(experiment),
        attempt_status=attempt_status(experiment),
    )


def build_progress_view(
    unit_of_work,
    session: InvestigationSession,
    group: ClassroomGroup,
) -> GroupProgressView:
    experiment = unit_of_work.investigation.get_latest_experiment_by_group(
        session.session_id,
        group.group_id,
    )
    memberships = unit_of_work.groups.list_memberships(group.group_id)
    member_count = sum(1 for membership in memberships if membership.is_active)

    review = (
        latest_review(unit_of_work, experiment.experiment_id)
        if experiment is not None
        else None
    )

    return GroupProgressView(
        group_id=group.group_id,
        group_name=group.name,
        member_count=member_count,
        attempt_id=attempt_id(experiment),
        attempt_status=attempt_status(experiment),
        stage=evidence_stage(experiment),
        revision_number=experiment.revision_number if experiment else None,
        prediction_saved=(
            experiment.prediction is not None if experiment else False
        ),
        trial_count=len(experiment.trials) if experiment else 0,
        explanation_saved=bool(experiment.explanation) if experiment else False,
        submitted_at=(
            experiment.updated_at
            if experiment is not None
            and experiment.status
            in (ExperimentStatus.SUBMITTED, ExperimentStatus.REVIEWED)
            else None
        ),
        last_activity_at=experiment.updated_at if experiment else None,
        review_decision=review.decision.value if review else None,
    )


def session_completion_percent(progress_rows) -> int:
    if not progress_rows:
        return 0
    submitted = sum(
        1
        for row in progress_rows
        if row.attempt_status in ("submitted", "reviewed")
    )
    return int(round(100 * submitted / len(progress_rows)))


def build_recent_view(
    unit_of_work,
    session: InvestigationSession,
    classroom_name: str | None,
) -> RecentInvestigationView:
    groups = unit_of_work.groups.list_by_session(session.session_id)
    active_groups = [
        group for group in groups if group.status is GroupStatus.ACTIVE
    ]
    progress_rows = [
        build_progress_view(unit_of_work, session, group)
        for group in active_groups
    ]
    submitted = sum(
        1
        for row in progress_rows
        if row.attempt_status in ("submitted", "reviewed")
    )
    pending = sum(
        1 for row in progress_rows if row.attempt_status == "submitted"
    )

    return RecentInvestigationView(
        session_id=session.session_id,
        title=session.title,
        classroom_name=classroom_name,
        status=session.status.value,
        access_mode=session.access_mode.value,
        group_count=len(active_groups),
        submitted_count=submitted,
        completion_percent=session_completion_percent(progress_rows),
        pending_review_count=pending,
        updated_at=session.closed_at or session.paused_at or
        session.started_at or session.created_at,
    )


def ensure_runner_actors(unit_of_work, session: InvestigationSession) -> None:
    """Create (or reuse) one non-login student actor per active group."""
    from datetime import datetime, timezone
    from uuid import uuid4

    from app.models.identity import Actor

    now = datetime.now(timezone.utc)
    groups = unit_of_work.groups.list_by_session(session.session_id)

    for group in groups:
        if group.status is not GroupStatus.ACTIVE:
            continue

        runner_id = unit_of_work.investigation.get_runner_actor_id(
            group.group_id
        )
        if runner_id is not None:
            membership = unit_of_work.groups.get_membership(
                group.group_id,
                runner_id,
            )
            if membership is not None and membership.is_active:
                # Guarantee the session membership too (older rows).
                ensure_session_membership(
                    unit_of_work, session.session_id, runner_id, now
                )
                continue

        runner = Actor(
            actor_id=uuid4(),
            actor_type=ActorType.STUDENT,
            display_name=f"Group Runner {group.name}"[:80],
            status=ActorStatus.ACTIVE,
            user_id=None,
        )
        unit_of_work.actors.save(runner)
        ensure_session_membership(
            unit_of_work, session.session_id, runner.actor_id, now
        )
        unit_of_work.groups.add_membership(
            GroupMembership(
                membership_id=uuid4(),
                group_id=group.group_id,
                session_id=session.session_id,
                actor_id=runner.actor_id,
                joined_at=now,
                role=GroupMemberRole.MEMBER,
                is_active=True,
            )
        )
        unit_of_work.investigation.set_runner_actor_id(
            group.group_id,
            session.session_id,
            runner.actor_id,
        )
