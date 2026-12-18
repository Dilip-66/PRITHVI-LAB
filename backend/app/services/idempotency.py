"""Domain idempotency contract for PRITHVI LAB.

This module models idempotency keys and stored results. It does not provide
durable deduplication; a later database-backed implementation is required
to persist these records safely across processes and restarts.
"""

from dataclasses import dataclass
from uuid import UUID

from app.core.domain_errors import IdempotencyConflictError


_MAX_OPERATION_LENGTH = 100
_MAX_KEY_LENGTH = 200
_MAX_FINGERPRINT_LENGTH = 512
_MAX_RESULT_REFERENCE_LENGTH = 512

# Placeholder stored in a claimed record until the operation finishes.
# An incomplete record must never resolve to a completed operation.
PENDING_RESULT_REFERENCE = "pending"


def _require_bounded_string(
    value: object,
    field_name: str,
    max_length: int,
) -> str:
    if not isinstance(value, str):
        raise ValueError(
            f"{field_name} must be a non-empty string, "
            f"got {type(value).__name__}."
        )

    normalized = value.strip()
    if not normalized:
        raise ValueError(f"{field_name} must be a non-empty string.")

    if len(normalized) > max_length:
        raise ValueError(
            f"{field_name} must be at most {max_length} characters."
        )

    return normalized


@dataclass(frozen=True, slots=True)
class IdempotencyKey:
    """Identity of one actor-initiated, retry-safe operation."""

    actor_id: UUID
    operation: str
    key: str

    def __post_init__(self) -> None:
        if not isinstance(self.actor_id, UUID):
            raise ValueError(
                "actor_id must be a uuid.UUID instance, "
                f"got {type(self.actor_id).__name__}."
            )

        object.__setattr__(
            self,
            "operation",
            _require_bounded_string(
                self.operation,
                "operation",
                _MAX_OPERATION_LENGTH,
            ),
        )
        object.__setattr__(
            self,
            "key",
            _require_bounded_string(
                self.key,
                "key",
                _MAX_KEY_LENGTH,
            ),
        )


@dataclass(frozen=True, slots=True)
class IdempotencyRecord:
    """A previously stored idempotency result."""

    idempotency_key: IdempotencyKey
    request_fingerprint: str
    result_reference: str

    def __post_init__(self) -> None:
        if not isinstance(self.idempotency_key, IdempotencyKey):
            raise ValueError(
                "idempotency_key must be an IdempotencyKey instance."
            )

        object.__setattr__(
            self,
            "request_fingerprint",
            _require_bounded_string(
                self.request_fingerprint,
                "request_fingerprint",
                _MAX_FINGERPRINT_LENGTH,
            ),
        )
        object.__setattr__(
            self,
            "result_reference",
            _require_bounded_string(
                self.result_reference,
                "result_reference",
                _MAX_RESULT_REFERENCE_LENGTH,
            ),
        )


def resolve_idempotent_request(
    existing_record: IdempotencyRecord,
    idempotency_key: IdempotencyKey,
    request_fingerprint: str,
) -> str:
    """Return the previous result reference for an equivalent retry.

    The same actor, operation, and key with the same request fingerprint is
    an equivalent retry. Any difference in key or fingerprint is a conflict.
    """
    if not isinstance(existing_record, IdempotencyRecord):
        raise ValueError(
            "existing_record must be an IdempotencyRecord instance."
        )

    if not isinstance(idempotency_key, IdempotencyKey):
        raise ValueError(
            "idempotency_key must be an IdempotencyKey instance."
        )

    fingerprint = _require_bounded_string(
        request_fingerprint,
        "request_fingerprint",
        _MAX_FINGERPRINT_LENGTH,
    )

    if existing_record.idempotency_key != idempotency_key:
        raise IdempotencyConflictError(
            "The idempotency key conflicts with a different operation."
        )

    if existing_record.request_fingerprint != fingerprint:
        raise IdempotencyConflictError(
            "The idempotency key was reused with a different request "
            "fingerprint."
        )

    if existing_record.result_reference == PENDING_RESULT_REFERENCE:
        raise IdempotencyConflictError(
            "The idempotency record contains an incomplete result. "
            "The request is being processed or was interrupted before "
            "completion."
        )

    return existing_record.result_reference
