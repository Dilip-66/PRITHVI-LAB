"""Application service for classroom session creation."""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from uuid import UUID, uuid4

from app.core.config import get_settings
from app.core.domain_errors import (
    ConflictError,
    IdempotencyConflictError,
    PermissionDeniedError,
)
from app.core.unit_of_work import UnitOfWork
from app.models.classroom import (
    ClassroomSession,
    SessionMembership,
    SessionMemberRole,
    SessionStatus,
)
from app.models.identity import Actor, ActorStatus, ActorType
from app.security.join_codes import generate_join_code
from app.services.idempotency import (
    IdempotencyKey,
    IdempotencyRecord,
    resolve_idempotent_request,
)

_OPERATION = "create_classroom_session"
_RESULT_PREFIX = "classroom-session:"
_MAX_JOIN_CODE_ATTEMPTS = 5


@dataclass(frozen=True, slots=True)
class CreateSessionResult:
    """Outcome of a classroom session creation."""

    session_id: UUID
    owner_actor_id: UUID
    join_code: str | None
    join_code_available: bool
    created_at: datetime
    expires_at: datetime
    status: SessionStatus


class ClassroomSessionApplicationService:
    """Create classroom sessions atomically with idempotency guarantees."""

    def __init__(self, unit_of_work: UnitOfWork) -> None:
        self._unit_of_work = unit_of_work

    def create_session(
        self,
        actor: Actor,
        idempotency_key: IdempotencyKey,
        request_fingerprint: str,
        result_reference: str,
        duration_minutes: int,
    ) -> CreateSessionResult:
        """Create a classroom session, exactly once per idempotency key.

        The authenticated actor must be an active teacher. The session,
        owner membership, and idempotency record are written through the
        same Unit of Work so the transaction rolls back if any write fails.

        On a retried request with the same idempotency key and fingerprint,
        the stored session is returned without revealing the join code again.
        Reusing the same key with a different fingerprint raises
        IdempotencyConflictError.
        """
        uow = self._unit_of_work
        uow._require_active()

        # Authorization: only active teachers can create sessions.
        if actor.actor_type is not ActorType.TEACHER:
            raise PermissionDeniedError(
                "Only teachers can create classroom sessions."
            )
        if actor.status is not ActorStatus.ACTIVE:
            raise PermissionDeniedError(
                "Actor must be active to create a session."
            )

        # Parse the caller-supplied result reference for session metadata.
        try:
            reference_data = json.loads(result_reference)
            session_id = UUID(reference_data["session_id"])
            owner_actor_id = UUID(reference_data["owner_actor_id"])
            created_at = datetime.fromisoformat(reference_data["created_at"])
            expires_at = datetime.fromisoformat(reference_data["expires_at"])
            status = SessionStatus(reference_data["status"])
        except (json.JSONDecodeError, KeyError, ValueError, TypeError) as exc:
            raise ValueError(
                "result_reference must contain session metadata as JSON."
            ) from exc

        # Idempotency: claim the key atomically.
        record = IdempotencyRecord(
            idempotency_key=idempotency_key,
            request_fingerprint=request_fingerprint,
            result_reference=result_reference,
        )

        if uow.idempotency.add_if_absent(record):
            # First execution: generate a join code, checking for collisions.
            settings = get_settings()
            join_code_data = None
            for _attempt in range(_MAX_JOIN_CODE_ATTEMPTS):
                candidate = generate_join_code(settings.JOIN_CODE_PEPPER)
                existing = uow.sessions.get_by_join_code_digest(candidate.digest)
                if existing is None:
                    join_code_data = candidate
                    break

            if join_code_data is None:
                raise ConflictError(
                    "Unable to generate a unique join code after "
                    f"{_MAX_JOIN_CODE_ATTEMPTS} attempts."
                )

            now = datetime.now(timezone.utc)
            expires_at = now + timedelta(minutes=duration_minutes)

            session = ClassroomSession(
                session_id=session_id,
                owner_actor_id=owner_actor_id,
                join_code_hash=join_code_data.digest,
                created_at=created_at,
                expires_at=expires_at,
                status=status,
            )
            uow.sessions.save(session)

            membership = SessionMembership(
                membership_id=uuid4(),
                session_id=session_id,
                actor_id=owner_actor_id,
                joined_at=created_at,
                role=SessionMemberRole.OWNER,
                is_active=True,
            )
            uow.sessions.add_membership(membership)

            return CreateSessionResult(
                session_id=session_id,
                owner_actor_id=owner_actor_id,
                join_code=join_code_data.code,
                join_code_available=True,
                created_at=created_at,
                expires_at=expires_at,
                status=status,
            )

        # Retry: validate the fingerprint and return the stored result.
        existing = uow.idempotency.get_by_key(idempotency_key)
        if existing is None:
            raise RuntimeError(
                "Idempotency record missing after add_if_absent "
                "returned False."
            )
        resolve_idempotent_request(
            existing,
            idempotency_key,
            request_fingerprint,
        )

        reference_data = json.loads(existing.result_reference)
        return CreateSessionResult(
            session_id=UUID(reference_data["session_id"]),
            owner_actor_id=UUID(reference_data["owner_actor_id"]),
            join_code=None,
            join_code_available=False,
            created_at=datetime.fromisoformat(
                reference_data["created_at"]
            ),
            expires_at=datetime.fromisoformat(
                reference_data["expires_at"]
            ),
            status=SessionStatus(reference_data["status"]),
        )
