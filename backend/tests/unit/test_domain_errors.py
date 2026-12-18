import pytest

from app.core.domain_errors import (
    ConflictError,
    DomainError,
    IdempotencyConflictError,
    InvalidStateTransitionError,
    NotFoundError,
    PermissionDeniedError,
    SessionNotJoinableError,
)


@pytest.mark.parametrize(
    "error_type",
    [
        NotFoundError,
        PermissionDeniedError,
        InvalidStateTransitionError,
        ConflictError,
        SessionNotJoinableError,
        IdempotencyConflictError,
    ],
)
def test_domain_errors_inherit_from_domain_error(error_type):
    assert issubclass(error_type, DomainError)


def test_session_not_joinable_is_an_invalid_state_transition():
    assert issubclass(
        SessionNotJoinableError, InvalidStateTransitionError
    )


def test_idempotency_conflict_is_a_conflict():
    assert issubclass(IdempotencyConflictError, ConflictError)


def test_domain_error_preserves_message():
    error = DomainError("domain failure")

    assert str(error) == "domain failure"
    assert isinstance(error, Exception)
