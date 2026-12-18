"""Student-facing session access for investigation workspaces.

A session code identifies the investigation; a per-group credential
authorises the group workspace. Neither ever returns another group's
private information, and both are rate limited.
"""

from datetime import datetime, timezone
from uuid import UUID

from app.core.domain_errors import (
    NotFoundError,
    PermissionDeniedError,
    SessionNotJoinableError,
)
from app.models.investigation import (
    InvestigationAccessMode,
    InvestigationStatus,
)
from app.security.join_codes import hash_join_code, normalize_join_code
from app.security.group_tokens import (
    GROUP_TOKEN_TTL_SECONDS,
    TOKEN_TYPE_GROUP,
    GroupTokenPayload,
    mint_group_token,
)
from app.security.rate_limit import SlidingWindowRateLimiter
from app.services.investigation_support import (
    build_group_view,
    ensure_runner_actors,
)

# 5 failed attempts per minute per session for group codes;
# 10 join attempts per minute per session for session codes.
_join_limiter = SlidingWindowRateLimiter(10, 60)
_group_limiter = SlidingWindowRateLimiter(5, 60)


def _now() -> datetime:
    return datetime.now(timezone.utc)


class StudentAccessApplicationService:
    """Join, authorise and resolve student group workspaces."""

    def __init__(self, unit_of_work) -> None:
        self._unit_of_work = unit_of_work

    def _load_joinable_session(
        self,
        raw_code: str,
        pepper: str,
    ):
        try:
            normalized = normalize_join_code(raw_code)
        except ValueError:
            raise NotFoundError(
                "That session code is not valid. Check the code and try again."
            ) from None

        session = self._unit_of_work.investigation.get_by_join_code_digest(
            _digest(normalized, pepper)
        )

        if session is None:
            raise NotFoundError(
                "That session code is not valid. Check the code and try again."
            )

        if session.status is InvestigationStatus.CLOSED:
            raise SessionNotJoinableError(
                "This investigation has been closed by the teacher."
            )

        if session.status is InvestigationStatus.PAUSED:
            raise SessionNotJoinableError(
                "This investigation is paused by the teacher. Try again when it resumes."
            )

        if session.status is not InvestigationStatus.ACTIVE:
            raise SessionNotJoinableError(
                "This investigation has not started yet."
            )

        if session.access_mode is not InvestigationAccessMode.STUDENT_DEVICES:
            raise SessionNotJoinableError(
                "This investigation runs on the shared classroom device."
            )

        if session.is_joinable(_now()) is False:
            raise SessionNotJoinableError(
                "This session has expired. Ask the teacher for a new code."
            )

        return session

    def join_session(self, raw_code: str, pepper: str) -> dict:
        if not _join_limiter.hit("join:" + raw_code.strip().lower()):
            raise SessionNotJoinableError(
                "Too many attempts. Please wait a minute and try again."
            )

        session = self._load_joinable_session(raw_code, pepper)
        _join_limiter.reset("join:" + raw_code.strip().lower())

        return {
            "session_id": session.session_id,
            "title": session.title,
            "experiment_key": session.experiment_key,
            "experiment_version": session.experiment_version,
            "access_mode": session.access_mode.value,
            "status": session.status.value,
        }

    def authorize_group(
        self,
        raw_session_code: str,
        raw_group_code: str,
        pepper: str,
    ) -> dict:
        session = self._load_joinable_session(raw_session_code, pepper)

        if not _group_limiter.hit(f"group:{session.session_id}"):
            raise PermissionDeniedError(
                "Too many attempts. Please wait a minute and try again."
            )

        try:
            normalized_group = normalize_join_code(raw_group_code)
        except ValueError:
            raise PermissionDeniedError(
                "That group credential is not valid. Ask the teacher."
            ) from None

        digest = _digest(normalized_group, pepper)
        credential = self._unit_of_work.investigation.get_group_credential_by_hash(
            session.session_id,
            digest,
        )

        if credential is None or not credential.is_active():
            raise PermissionDeniedError(
                "That group credential is not valid. Ask the teacher."
            )

        group = self._unit_of_work.groups.get_by_id(credential.group_id)
        if group is None or group.session_id != session.session_id:
            raise PermissionDeniedError(
                "That group credential is not valid for this session."
            )

        _group_limiter.reset(f"group:{session.session_id}")
        used_at = _now()
        self._unit_of_work.investigation.touch_group_credential(
            credential.credential_id,
            used_at,
        )

        # Runner actors are normally created at start; recover here if a
        # legacy session lacks them so access never half-fails.
        ensure_runner_actors(self._unit_of_work, session)

        runner_actor_id = self._unit_of_work.investigation.get_runner_actor_id(
            group.group_id
        )
        if runner_actor_id is None:
            raise PermissionDeniedError(
                "This group workspace is not ready. Ask the teacher."
            )

        token = mint_group_token(
            token_type=TOKEN_TYPE_GROUP,
            session_id=session.session_id,
            group_id=group.group_id,
            runner_actor_id=runner_actor_id,
            access_epoch=session.access_epoch,
            secret=pepper,
            ttl_seconds=GROUP_TOKEN_TTL_SECONDS,
        )

        experiment = self._unit_of_work.investigation.get_latest_experiment_by_group(
            session.session_id,
            group.group_id,
        )

        role_map = {
            assignment.actor_id: assignment.role.value
            for assignment in self._unit_of_work.investigation.list_role_assignments(
                session.session_id,
                group_id=group.group_id,
            )
        }
        group_view = build_group_view(
            self._unit_of_work,
            session.session_id,
            group,
            role_map,
        )
        # Never expose the pseudo runner actor to students.
        group_view.members = [
            member
            for member in group_view.members
            if member.actor_id != runner_actor_id
        ]
        group_view.member_count = len(group_view.members)

        return {
            "session_id": session.session_id,
            "title": session.title,
            "experiment_key": session.experiment_key,
            "experiment_version": session.experiment_version,
            "access_mode": session.access_mode.value,
            "token": token,
            "attempt_id": (
                experiment.experiment_id if experiment is not None else None
            ),
            "group": group_view.model_dump(mode="json"),
        }

    def get_me(self, runner_actor_id: UUID, payload: GroupTokenPayload) -> dict:
        session = self._unit_of_work.investigation.get_investigation_session(
            payload.session_id
        )
        if session is None:
            raise NotFoundError("The investigation session does not exist.")

        group = self._unit_of_work.groups.get_by_id(payload.group_id)
        if group is None:
            raise NotFoundError("The group no longer exists.")

        experiment = self._unit_of_work.investigation.get_latest_experiment_by_group(
            session.session_id,
            group.group_id,
        )

        role_map = {
            assignment.actor_id: assignment.role.value
            for assignment in self._unit_of_work.investigation.list_role_assignments(
                session.session_id,
                group_id=group.group_id,
            )
        }
        group_view = build_group_view(
            self._unit_of_work,
            session.session_id,
            group,
            role_map,
        )
        group_view.members = [
            member
            for member in group_view.members
            if member.actor_id != payload.runner_actor_id
        ]
        group_view.member_count = len(group_view.members)

        return {
            "session_id": session.session_id,
            "title": session.title,
            "experiment_key": session.experiment_key,
            "experiment_version": session.experiment_version,
            "access_mode": session.access_mode.value,
            "status": session.status.value,
            "attempt_id": (
                experiment.experiment_id if experiment is not None else None
            ),
            "group": group_view.model_dump(mode="json"),
        }


def _digest(normalized_code: str, pepper: str) -> str:
    return hash_join_code(normalized_code, pepper)
