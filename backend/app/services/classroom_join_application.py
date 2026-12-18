"""Application service for joining classroom sessions."""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import datetime, timezone
from uuid import UUID, uuid4

from app.core.domain_errors import (
    ConflictError,
    NotFoundError,
    PermissionDeniedError,
    SessionNotJoinableError,
)
from app.core.unit_of_work import UnitOfWork
from app.models.classroom import (
    SessionMemberRole,
    SessionMembership,
    SessionStatus,
)
from app.models.identity import Actor, ActorStatus, ActorType
from app.security.join_codes import hash_join_code, normalize_join_code
from app.services.idempotency import (
    IdempotencyKey,
    IdempotencyRecord,
    resolve_idempotent_request,
)

_OPERATION = "join_classroom_session"
_RESULT_PREFIX = "classroom-session:"


@dataclass(frozen=True, slots=True)
class JoinSessionResult:
    """Outcome of a classroom session join."""

    session_id: UUID
    membership_id: UUID
    joined_at: datetime
    expires_at: datetime
    status: SessionStatus
    role: SessionMemberRole


class ClassroomJoinApplicationService:
    """Join a student to a classroom session using a join code."""

    def __init__(self, unit_of_work: UnitOfWork) -> None:
        self._unit_of_work = unit_of_work

    def join_session(
        self,
        actor: Actor,
        idempotency_key: IdempotencyKey,
        request_fingerprint: str,
        result_reference: str,
        join_code: str,
        pepper: str,
    ) -> JoinSessionResult:
        """Join a student to a session, exactly once per idempotency key.

        Authorization: only active students may join. Teachers and guests
        are rejected. An inactive actor is rejected.

        The join code is normalized and verified against the stored digest.
        The session is locked with FOR UPDATE to prevent concurrent joins
        from creating duplicate memberships.

        On a retried request with the same idempotency key and fingerprint,
        the stored membership is returned without re-executing the join.
        Reusing the same key with a different fingerprint raises
        IdempotencyConflictError.
        """
        uow = self._unit_of_work
        uow._require_active()

        # Authorization: only active students may join.
        if actor.actor_type is not ActorType.STUDENT:
            raise PermissionDeniedError(
                "Only students can join classroom sessions."
            )
        if actor.status is not ActorStatus.ACTIVE:
            raise PermissionDeniedError(
                "Actor must be active to join a session."
            )

        # Normalize and hash the join code for lookup.
        try:
            normalized_code = normalize_join_code(join_code)
        except ValueError as exc:
            raise NotFoundError("Invalid or unavailable join code.") from exc

        digest = hash_join_code(normalized_code, pepper)

        # Lock the session row while processing the join.
        session = uow.sessions.get_by_join_code_digest_for_update(digest)
        if session is None:
            raise NotFoundError("Invalid or unavailable join code.")

        # Verify the session is joinable.
        now = datetime.now(timezone.utc)
        if not session.is_joinable(now):
            raise SessionNotJoinableError(
                "Session is closed or expired and cannot be joined."
            )

        # Idempotency: claim the key atomically.
        record = IdempotencyRecord(
            idempotency_key=idempotency_key,
            request_fingerprint=request_fingerprint,
            result_reference=result_reference,
        )

        if uow.idempotency.add_if_absent(record):
            # First execution: check for existing membership (idempotent by
            # actor+session uniqueness) and insert if absent.
            existing = uow.sessions.get_membership(session.session_id, actor.actor_id)
            if existing is not None:
                if existing.is_active:
                    return JoinSessionResult(
                        session_id=session.session_id,
                        membership_id=existing.membership_id,
                        joined_at=existing.joined_at,
                        expires_at=session.expires_at,
                        status=session.status,
                        role=existing.role,
                    )
                raise SessionNotJoinableError(
                    "Previous membership is inactive; rejoin is rejected."
                )

            membership = SessionMembership(
                membership_id=uuid4(),
                session_id=session.session_id,
                actor_id=actor.actor_id,
                joined_at=now,
                role=SessionMemberRole.PARTICIPANT,
                is_active=True,
            )
            uow.sessions.add_membership(membership)

            return JoinSessionResult(
                session_id=session.session_id,
                membership_id=membership.membership_id,
                joined_at=membership.joined_at,
                expires_at=session.expires_at,
                status=session.status,
                role=membership.role,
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
        return JoinSessionResult(
            session_id=UUID(reference_data["session_id"]),
            membership_id=UUID(reference_data["membership_id"]),
            joined_at=datetime.fromisoformat(reference_data["joined_at"]),
            expires_at=datetime.fromisoformat(reference_data["expires_at"]),
            status=SessionStatus(reference_data["status"]),
            role=SessionMemberRole(reference_data["role"]),
        )
