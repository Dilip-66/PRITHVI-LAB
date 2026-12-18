"""Shared classroom-device workflow for investigation sessions.

Only one group may drive the shared workspace at a time. Activation
mints a scoped shared-device pass; switching groups revokes the previous
pass by bumping the session's access epoch. The teacher stays signed in
on the device throughout.
"""

from dataclasses import replace
from datetime import datetime, timezone
from uuid import UUID

from app.core.domain_errors import (
    ConflictError,
    InvalidStateTransitionError,
    NotFoundError,
    PermissionDeniedError,
)
from app.models.classroom import GroupStatus
from app.models.identity import Actor
from app.models.investigation import (
    InvestigationAccessMode,
    InvestigationStatus,
)
from app.security.group_tokens import (
    SHARED_DEVICE_TOKEN_TTL_SECONDS,
    TOKEN_TYPE_SHARED_DEVICE,
    mint_group_token,
)
from app.services.investigation_support import (
    ensure_runner_actors,
    require_owned_session,
    require_teacher,
)


def _now() -> datetime:
    return datetime.now(timezone.utc)


class SharedDeviceApplicationService:
    """Activate, switch, lock and inspect the shared workspace."""

    def __init__(self, unit_of_work) -> None:
        self._unit_of_work = unit_of_work

    def _require_shared_session(self, actor: Actor, session_id: UUID, for_update: bool = True):
        session = require_owned_session(
            self._unit_of_work,
            session_id,
            actor,
            for_update=for_update,
        )
        if session.access_mode is not InvestigationAccessMode.SHARED_DEVICE:
            raise ConflictError(
                "This investigation runs on student-owned devices."
            )
        return session

    def activate_group(
        self,
        actor: Actor,
        session_id: UUID,
        group_id: UUID,
        pepper: str,
    ) -> dict:
        require_teacher(actor)
        session = self._require_shared_session(actor, session_id)

        if session.status is not InvestigationStatus.ACTIVE:
            raise InvalidStateTransitionError(
                "The shared workspace can only be used while the session is active. "
                "Resume the session first."
            )

        group = self._unit_of_work.groups.get_by_id(group_id)
        if group is None or group.session_id != session_id:
            raise NotFoundError("The group does not belong to this session.")

        if group.status is not GroupStatus.ACTIVE:
            raise ConflictError("This group is archived.")

        now = _now()
        ensure_runner_actors(self._unit_of_work, session)

        # Handing over: pin the workspace to this group and bump the
        # epoch so any previously issued shared-device pass is revoked.
        new_epoch = self._unit_of_work.investigation.bump_access_epoch(
            session_id
        )
        self._unit_of_work.investigation.upsert_workspace_state(
            session_id,
            active_group_id=group_id,
            locked=False,
            updated_at=now,
        )

        runner_actor_id = self._unit_of_work.investigation.get_runner_actor_id(
            group_id
        )
        assert runner_actor_id is not None

        token = mint_group_token(
            token_type=TOKEN_TYPE_SHARED_DEVICE,
            session_id=session_id,
            group_id=group_id,
            runner_actor_id=runner_actor_id,
            access_epoch=new_epoch,
            secret=pepper,
            ttl_seconds=SHARED_DEVICE_TOKEN_TTL_SECONDS,
        )

        experiment = self._unit_of_work.investigation.get_latest_experiment_by_group(
            session_id,
            group_id,
        )

        self._unit_of_work.investigation.record_audit_event(
            actor_id=actor.actor_id,
            session_id=session_id,
            classroom_id=session.classroom_id,
            action="shared_device_group_activated",
            details={
                "group_id": str(group_id),
                "group_name": group.name,
            },
            created_at=now,
        )

        return {
            "session_id": session_id,
            "group_id": group_id,
            "group_name": group.name,
            "token": token,
            "attempt_id": (
                experiment.experiment_id if experiment is not None else None
            ),
        }

    def lock(
        self,
        actor: Actor,
        session_id: UUID,
    ) -> dict:
        require_teacher(actor)
        session = self._require_shared_session(actor, session_id)

        if session.status is not InvestigationStatus.ACTIVE:
            raise InvalidStateTransitionError(
                "The workspace can only be locked while the session is active."
            )

        now = _now()
        state = self._unit_of_work.investigation.get_workspace_state(session_id)
        active_group_id = state.active_group_id if state else None
        new_state = self._unit_of_work.investigation.upsert_workspace_state(
            session_id,
            active_group_id=active_group_id,
            locked=True,
            updated_at=now,
        )
        self._unit_of_work.investigation.record_audit_event(
            actor_id=actor.actor_id,
            session_id=session_id,
            classroom_id=session.classroom_id,
            action="shared_device_locked",
            details={},
            created_at=now,
        )
        return {
            "session_id": session_id,
            "active_group_id": (
                str(new_state.active_group_id)
                if new_state.active_group_id
                else None
            ),
            "locked": new_state.locked,
            "updated_at": new_state.updated_at.isoformat(),
        }

    def unlock(
        self,
        actor: Actor,
        session_id: UUID,
    ) -> dict:
        require_teacher(actor)
        session = self._require_shared_session(actor, session_id)

        if session.status is not InvestigationStatus.ACTIVE:
            raise InvalidStateTransitionError(
                "The workspace can only be unlocked while the session is active."
            )

        now = _now()
        state = self._unit_of_work.investigation.get_workspace_state(session_id)
        active_group_id = state.active_group_id if state else None
        new_state = self._unit_of_work.investigation.upsert_workspace_state(
            session_id,
            active_group_id=active_group_id,
            locked=False,
            updated_at=now,
        )
        self._unit_of_work.investigation.record_audit_event(
            actor_id=actor.actor_id,
            session_id=session_id,
            classroom_id=session.classroom_id,
            action="shared_device_unlocked",
            details={},
            created_at=now,
        )
        return {
            "session_id": session_id,
            "active_group_id": (
                str(new_state.active_group_id)
                if new_state.active_group_id
                else None
            ),
            "locked": new_state.locked,
            "updated_at": new_state.updated_at.isoformat(),
        }

    def state(
        self,
        actor: Actor,
        session_id: UUID,
    ) -> dict:
        require_teacher(actor)
        session = require_owned_session(self._unit_of_work, session_id, actor)

        state = self._unit_of_work.investigation.get_workspace_state(session_id)
        active_group_name = None
        if state and state.active_group_id:
            group = self._unit_of_work.groups.get_by_id(state.active_group_id)
            active_group_name = group.name if group else None

        return {
            "session_id": session_id,
            "access_mode": session.access_mode.value,
            "status": session.status.value,
            "active_group_id": (
                str(state.active_group_id)
                if state and state.active_group_id
                else None
            ),
            "active_group_name": active_group_name,
            "locked": bool(state.locked) if state else False,
            "updated_at": (
                state.updated_at.isoformat()
                if state
                else session.created_at.isoformat()
            ),
        }
