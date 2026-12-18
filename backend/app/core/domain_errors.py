"""Domain-level errors for PRITHVI LAB.

These errors describe business-rule failures. They are transport-agnostic
and do not depend on FastAPI, a database, or any authentication provider.
"""


class DomainError(Exception):
    """Base class for all PRITHVI LAB domain errors."""


class NotFoundError(DomainError):
    """A requested domain entity does not exist."""


class PermissionDeniedError(DomainError):
    """An actor is not permitted to perform the requested action."""


class InvalidStateTransitionError(DomainError):
    """An entity cannot move from its current state to the requested state."""


class ConflictError(DomainError):
    """The requested action conflicts with existing domain state."""


class SessionNotJoinableError(InvalidStateTransitionError):
    """A session cannot be joined in its current state or at this time."""


class IdempotencyConflictError(ConflictError):
    """The same idempotency key was reused with different input."""
