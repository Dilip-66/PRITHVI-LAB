"""Application service for investigation sessions.

An investigation session is a ``classroom_sessions`` row carrying the
investigation metadata added in migration 202611180001. This service
owns the session lifecycle (draft → active → paused → closed), group
allocation across investigations, session-scoped role assignments,
scoped credential generation, and live progress aggregation.
"""

from dataclasses import replace
from datetime import datetime, timedelta, timezone
from uuid import UUID, uuid4

from app.core.domain_errors import (
    ConflictError,
    InvalidStateTransitionError,
    NotFoundError,
    PermissionDeniedError,
)
from app.models.classroom import (
    ClassroomGroup,
    GroupMembership,
    GroupMemberRole,
    GroupStatus,
    TeacherReviewGrant,
)
from app.models.identity import Actor, ActorStatus, ActorType
from app.models.investigation import (
    GroupRole,
    InvestigationAccessMode,
    InvestigationSession,
    InvestigationStatus,
)
from app.security.join_codes import (
    generate_join_code,
    hash_join_code,
)
from app.services.classroom_group_application import (
    ClassroomGroupApplicationService,
)
from app.services.investigation_support import (
    build_progress_view,
    ensure_runner_actors,
    ensure_session_membership,
    require_owned_session,
    require_teacher,
    session_completion_percent,
)


def _now() -> datetime:
    return datetime.now(timezone.utc)


_DRAFT_TTL = timedelta(days=30)


def _placeholder_join_code_hash() -> str:
    # A digest of a random code that is never distributed; nobody can
    # join a draft session. Replaced with the real digest at start.
    return generate_join_code(
        "prithvi-draft-placeholder"
    ).digest


class InvestigationSessionApplicationService:
    """Manage investigation sessions end to end."""

    def __init__(self, unit_of_work) -> None:
        self._unit_of_work = unit_of_work
        self._groups = ClassroomGroupApplicationService(unit_of_work)

    # -------------------------------------------------------- #
    # Helpers
    # -------------------------------------------------------- #

    def _require_session(
        self,
        actor: Actor,
        session_id: UUID,
        *,
        for_update: bool = False,
    ) -> InvestigationSession:
        return require_owned_session(
            self._unit_of_work,
            session_id,
            actor,
            for_update=for_update,
        )

    def _require_classroom(self, actor: Actor, classroom_id: UUID):
        classroom = self._unit_of_work.investigation.get_classroom_by_id(
            classroom_id
        )
        if classroom is None:
            raise NotFoundError("The classroom does not exist.")
        if classroom.owner_actor_id != actor.actor_id:
            raise PermissionDeniedError(
                "You do not have access to this classroom."
            )
        return classroom

    def _role_map(self, session_id: UUID) -> dict[UUID, str]:
        assignments = self._unit_of_work.investigation.list_role_assignments(
            session_id
        )
        return {
            assignment.actor_id: assignment.role.value
            for assignment in assignments
        }

    def _clone_previous_groups(
        self,
        actor: Actor,
        classroom_id: UUID,
        new_session: InvestigationSession,
        now: datetime,
    ) -> int:
        """Clone groups + memberships from the classroom's latest session."""
        previous_sessions = (
            self._unit_of_work.investigation.list_sessions_by_classroom(
                classroom_id
            )
        )
        # Newest first; skip the row we just created (same session is
        # not in the list yet because we only cloned after insert, but
        # exclude it defensively).
        for previous in previous_sessions:
            if previous.session_id == new_session.session_id:
                continue
            old_groups = self._unit_of_work.groups.list_by_session(
                previous.session_id
            )
            old_active = [
                group
                for group in old_groups
                if group.status is GroupStatus.ACTIVE
            ]
            if not old_active:
                return 0

            cloned = 0
            for old_group in old_active:
                new_group = self._create_group_row(
                    new_session.session_id,
                    old_group.name,
                    now,
                )
                old_runner = self._unit_of_work.investigation.get_runner_actor_id(
                    old_group.group_id
                )
                memberships = self._unit_of_work.groups.list_memberships(
                    old_group.group_id
                )
                for membership in memberships:
                    if not membership.is_active:
                        continue
                    # Skip the source session's group-runner pseudo actor.
                    if old_runner is not None and membership.actor_id == old_runner:
                        continue
                    ensure_session_membership(
                        self._unit_of_work,
                        new_session.session_id,
                        membership.actor_id,
                        now,
                    )
                    self._unit_of_work.groups.add_membership(
                        GroupMembership(
                            membership_id=uuid4(),
                            group_id=new_group.group_id,
                            session_id=new_session.session_id,
                            actor_id=membership.actor_id,
                            joined_at=now,
                            role=membership.role,
                            is_active=True,
                        )
                    )

                # Re-apply role assignments for the cloned group.
                old_assignments = (
                    self._unit_of_work.investigation.list_role_assignments(
                        previous.session_id,
                        group_id=old_group.group_id,
                    )
                )
                if old_assignments:
                    cloned_assignments = [
                        (assignment.actor_id, assignment.role)
                        for assignment in old_assignments
                    ]
                    self._unit_of_work.investigation.replace_role_assignments(
                        new_session.session_id,
                        new_group.group_id,
                        cloned_assignments,
                        now,
                    )
                cloned += 1
            return cloned

        return 0

    def _create_group_row(
        self,
        session_id: UUID,
        name: str,
        now: datetime,
    ) -> ClassroomGroup:
        group = ClassroomGroup(
            group_id=uuid4(),
            session_id=session_id,
            name=name,
            created_at=now,
            status=GroupStatus.ACTIVE,
        )
        self._unit_of_work.groups.save(group)
        return group

    # -------------------------------------------------------- #
    # Creation
    # -------------------------------------------------------- #

    def create_session(
        self,
        actor: Actor,
        *,
        classroom_id: UUID,
        title: str,
        access_mode: str,
        experiment_key: str,
        experiment_version: str,
        groups: list[str] | None,
    ) -> tuple[InvestigationSession, int]:
        require_teacher(actor)
        self._require_classroom(actor, classroom_id)

        now = _now()
        session_id = uuid4()
        join_code_placeholder = _placeholder_join_code_hash()

        self._unit_of_work.investigation.create_investigation_session(
            session_id=session_id,
            owner_actor_id=actor.actor_id,
            classroom_id=classroom_id,
            title=title,
            experiment_key=experiment_key,
            experiment_version=experiment_version,
            access_mode=InvestigationAccessMode(access_mode),
            join_code_hash=join_code_placeholder,
            created_at=now,
            expires_at=now + _DRAFT_TTL,
        )

        session = self._unit_of_work.investigation.get_investigation_session(
            session_id
        )
        assert session is not None

        cloned_groups = 0
        if groups is None:
            cloned_groups = self._clone_previous_groups(
                actor,
                classroom_id,
                session,
                now,
            )
            if cloned_groups == 0:
                # First investigation in this classroom: start with three
                # named groups so the teacher never lands on an empty
                # roster. Names are editable afterwards.
                for index in range(1, 4):
                    self._create_group_row(
                        session_id,
                        f"Group {index}",
                        now,
                    )
                cloned_groups = 3
        else:
            for name in groups:
                self._create_group_row(session_id, name, now)
            cloned_groups = len(groups)

        # The owning teacher receives a session-wide review grant so the
        # review-grant protection on teacher_reviews stays meaningful.
        self._unit_of_work.review_grants.add_review_grant(
            TeacherReviewGrant(
                grant_id=uuid4(),
                teacher_actor_id=actor.actor_id,
                session_id=session_id,
                granted_at=now,
                experiment_id=None,
                revoked_at=None,
            )
        )

        self._unit_of_work.investigation.record_audit_event(
            actor_id=actor.actor_id,
            session_id=session_id,
            classroom_id=classroom_id,
            action="investigation_created",
            details={
                "title": title,
                "access_mode": access_mode,
                "experiment_key": experiment_key,
                "experiment_version": experiment_version,
                "groups": cloned_groups,
            },
            created_at=now,
        )

        return session, cloned_groups

    def update_session(
        self,
        actor: Actor,
        session_id: UUID,
        *,
        title: str | None = None,
        access_mode: str | None = None,
    ) -> InvestigationSession:
        session = self._require_session(actor, session_id, for_update=True)

        if session.status is not InvestigationStatus.DRAFT:
            raise ConflictError(
                "Only a draft investigation can be edited. Pause or close "
                "the session instead."
            )

        updated = replace(
            session,
            title=title.strip() if title is not None else session.title,
            access_mode=(
                InvestigationAccessMode(access_mode)
                if access_mode is not None
                else session.access_mode
            ),
        )
        self._unit_of_work.investigation.update_investigation_session(updated)
        return updated

    # -------------------------------------------------------- #
    # Lifecycle
    # -------------------------------------------------------- #

    def start_session(
        self,
        actor: Actor,
        session_id: UUID,
        pepper: str,
    ) -> tuple[InvestigationSession, str, dict[str, str]]:
        session = self._require_session(actor, session_id, for_update=True)

        if session.status is InvestigationStatus.DRAFT:
            pass
        else:
            raise InvalidStateTransitionError(
                f"The session is {session.status.value}; only a draft session can be started. "
                "A paused session can be resumed instead."
            )

        groups = self._unit_of_work.groups.list_by_session(session_id)
        active_groups = [
            group for group in groups if group.status is GroupStatus.ACTIVE
        ]
        if not active_groups:
            raise ConflictError(
                "Add at least one group before starting the investigation."
            )

        now = _now()
        for group in active_groups:
            memberships = self._unit_of_work.groups.list_memberships(
                group.group_id
            )
            student_members = [
                membership
                for membership in memberships
                if membership.is_active
            ]
            if not student_members:
                raise ConflictError(
                    f"Group '{group.name}' has no members. Add students or "
                    "remove the group before starting."
                )

        # Pin the join code and per-group credentials now. Raw codes are
        # returned exactly once, in this response.
        join_code = generate_join_code(pepper)
        group_codes: dict[str, str] = {}
        for group in active_groups:
            group_codes[str(group.group_id)] = self._issue_group_credential(
                session_id,
                group.group_id,
                pepper,
                now,
            )

        ensure_runner_actors(self._unit_of_work, session)

        updated = replace(
            session,
            status=InvestigationStatus.ACTIVE,
            join_code_hash=join_code.digest,
            started_at=now,
            paused_at=None,
            expires_at=now + _DRAFT_TTL,
        )
        self._unit_of_work.investigation.update_investigation_session(updated)
        self._unit_of_work.investigation.upsert_workspace_state(
            session_id,
            active_group_id=None,
            locked=False,
            updated_at=now,
        )
        new_epoch = self._unit_of_work.investigation.bump_access_epoch(
            session_id
        )
        updated = replace(updated, access_epoch=new_epoch)

        self._unit_of_work.investigation.record_audit_event(
            actor_id=actor.actor_id,
            session_id=session_id,
            classroom_id=session.classroom_id,
            action="session_started",
            details={
                "groups": len(active_groups),
                "access_mode": session.access_mode.value,
                "experiment_version": session.experiment_version,
            },
            created_at=now,
        )

        return updated, join_code.code, group_codes

    def pause_session(
        self,
        actor: Actor,
        session_id: UUID,
    ) -> InvestigationSession:
        session = self._require_session(actor, session_id, for_update=True)

        if session.status is not InvestigationStatus.ACTIVE:
            raise InvalidStateTransitionError(
                f"The session is {session.status.value}; only an active session can be paused."
            )

        now = _now()
        updated = replace(
            session,
            status=InvestigationStatus.PAUSED,
            paused_at=now,
        )
        self._unit_of_work.investigation.update_investigation_session(updated)
        self._unit_of_work.investigation.record_audit_event(
            actor_id=actor.actor_id,
            session_id=session_id,
            classroom_id=session.classroom_id,
            action="session_paused",
            details={},
            created_at=now,
        )
        return updated

    def resume_session(
        self,
        actor: Actor,
        session_id: UUID,
    ) -> tuple[InvestigationSession, None, None]:
        session = self._require_session(actor, session_id, for_update=True)

        if session.status is not InvestigationStatus.PAUSED:
            raise InvalidStateTransitionError(
                f"The session is {session.status.value}; only a paused session can be resumed."
            )

        now = _now()
        updated = replace(
            session,
            status=InvestigationStatus.ACTIVE,
            paused_at=None,
        )
        self._unit_of_work.investigation.update_investigation_session(updated)
        self._unit_of_work.investigation.record_audit_event(
            actor_id=actor.actor_id,
            session_id=session_id,
            classroom_id=session.classroom_id,
            action="session_resumed",
            details={},
            created_at=now,
        )
        return updated, None, None

    def close_session(
        self,
        actor: Actor,
        session_id: UUID,
    ) -> InvestigationSession:
        session = self._require_session(actor, session_id, for_update=True)

        if session.status is InvestigationStatus.CLOSED:
            return session

        if session.status is InvestigationStatus.DRAFT:
            raise InvalidStateTransitionError(
                "A draft session cannot be closed; delete it instead."
            )

        if session.status is InvestigationStatus.EXPIRED:
            raise InvalidStateTransitionError(
                "An expired session cannot be closed."
            )

        now = _now()
        self._unit_of_work.investigation.revoke_all_group_credentials(
            session_id,
            now,
        )
        updated = replace(
            session,
            status=InvestigationStatus.CLOSED,
            closed_at=now,
        )
        self._unit_of_work.investigation.update_investigation_session(updated)
        self._unit_of_work.investigation.upsert_workspace_state(
            session_id,
            active_group_id=None,
            locked=True,
            updated_at=now,
        )
        new_epoch = self._unit_of_work.investigation.bump_access_epoch(
            session_id
        )
        updated = replace(updated, access_epoch=new_epoch)
        self._unit_of_work.investigation.record_audit_event(
            actor_id=actor.actor_id,
            session_id=session_id,
            classroom_id=session.classroom_id,
            action="session_closed",
            details={},
            created_at=now,
        )
        return updated

    # -------------------------------------------------------- #
    # Credentials
    # -------------------------------------------------------- #

    def _issue_group_credential(
        self,
        session_id: UUID,
        group_id: UUID,
        pepper: str,
        now: datetime,
    ) -> str:
        raw_code = generate_join_code(pepper).code
        self._unit_of_work.investigation.upsert_group_credential(
            session_id,
            group_id,
            hash_join_code(raw_code, pepper),
            now,
        )
        return raw_code

    def regenerate_credentials(
        self,
        actor: Actor,
        session_id: UUID,
        pepper: str,
    ) -> tuple[str, dict[str, str]]:
        session = self._require_session(actor, session_id, for_update=True)

        if session.status is InvestigationStatus.CLOSED:
            raise ConflictError("A closed session cannot issue new codes.")

        now = _now()
        join_code = generate_join_code(pepper)
        groups = self._unit_of_work.groups.list_by_session(session_id)
        group_codes: dict[str, str] = {}
        for group in groups:
            if group.status is not GroupStatus.ACTIVE:
                continue
            group_codes[str(group.group_id)] = self._issue_group_credential(
                session_id,
                group.group_id,
                pepper,
                now,
            )

        updated = replace(
            session,
            join_code_hash=join_code.digest,
        )
        self._unit_of_work.investigation.update_investigation_session(updated)
        # Invalidate every outstanding student/shared-device pass.
        self._unit_of_work.investigation.bump_access_epoch(session_id)

        self._unit_of_work.investigation.record_audit_event(
            actor_id=actor.actor_id,
            session_id=session_id,
            classroom_id=session.classroom_id,
            action="credentials_regenerated",
            details={"groups": len(group_codes)},
            created_at=now,
        )
        return join_code.code, group_codes

    def revoke_credentials(
        self,
        actor: Actor,
        session_id: UUID,
    ) -> int:
        session = self._require_session(actor, session_id, for_update=True)
        now = _now()
        revoked = self._unit_of_work.investigation.revoke_all_group_credentials(
            session_id,
            now,
        )
        self._unit_of_work.investigation.bump_access_epoch(session_id)
        self._unit_of_work.investigation.record_audit_event(
            actor_id=actor.actor_id,
            session_id=session_id,
            classroom_id=session.classroom_id,
            action="credentials_revoked",
            details={"revoked": revoked},
            created_at=now,
        )
        return revoked

    def get_credential_state(
        self,
        actor: Actor,
        session_id: UUID,
    ) -> list[dict]:
        session = self._require_session(actor, session_id)
        rows = self._unit_of_work.investigation.list_group_credentials(
            session_id
        )
        return [
            {
                "group_id": str(credential.group_id),
                "created_at": credential.created_at.isoformat(),
                "revoked_at": (
                    credential.revoked_at.isoformat()
                    if credential.revoked_at
                    else None
                ),
                "last_used_at": (
                    credential.last_used_at.isoformat()
                    if credential.last_used_at
                    else None
                ),
            }
            for credential in rows
        ]
