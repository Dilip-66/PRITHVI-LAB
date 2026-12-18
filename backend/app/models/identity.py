"""Immutable identity domain models for PRITHVI LAB actors.

Actors represent the internal platform identity of a person. They are
deliberately independent of any authentication provider: a future
integration may link a registered actor to an external account through
``user_id``. Display names are presentation data only and must never be
used to establish ownership or authorization.
"""

from dataclasses import dataclass
from enum import Enum
from typing import TypeVar
from uuid import UUID


E = TypeVar("E", bound=Enum)


class ActorType(str, Enum):
    """The kind of actor participating in a PRITHVI LAB investigation."""

    TEACHER = "teacher"
    STUDENT = "student"
    GUEST = "guest"


class ActorStatus(str, Enum):
    """The lifecycle status of an actor identity."""

    ACTIVE = "active"
    SUSPENDED = "suspended"
    DEACTIVATED = "deactivated"


def _coerce_enum(value: object, enum_type: type[E], field_name: str) -> E:
    """Coerce an enum value, rejecting anything not part of the enum."""
    if isinstance(value, enum_type):
        return value

    if isinstance(value, str):
        try:
            return enum_type(value)
        except ValueError:
            pass

    valid_values = ", ".join(
        repr(member.value) for member in enum_type
    )
    raise ValueError(
        f"{field_name} must be a valid {enum_type.__name__}; "
        f"valid values are: {valid_values}."
    )


@dataclass(frozen=True, slots=True)
class Actor:
    """An immutable platform identity for a teacher, student, or guest.

    ``actor_id`` is the internal platform identifier. ``user_id`` is an
    optional future link to an authentication provider and is intentionally
    ``None`` for unregistered identities. Guest actors can never be linked
    to a permanent account because guest identity is separate by design.

    Instances are frozen: identity data must not change after creation.
    """

    actor_id: UUID
    actor_type: ActorType
    display_name: str
    status: ActorStatus = ActorStatus.ACTIVE
    user_id: UUID | None = None

    def __post_init__(self) -> None:
        self._validate_actor_id()
        self._validate_user_id()
        self._validate_actor_type()
        self._validate_status()
        self._validate_display_name()
        self._validate_guest_link()

    def _validate_actor_id(self) -> None:
        if not isinstance(self.actor_id, UUID):
            raise ValueError(
                "actor_id must be a uuid.UUID instance, "
                f"got {type(self.actor_id).__name__}."
            )

    def _validate_user_id(self) -> None:
        if self.user_id is not None and not isinstance(self.user_id, UUID):
            raise ValueError(
                "user_id must be a uuid.UUID instance or None, "
                f"got {type(self.user_id).__name__}."
            )

    def _validate_actor_type(self) -> None:
        object.__setattr__(
            self,
            "actor_type",
            _coerce_enum(self.actor_type, ActorType, "actor_type"),
        )

    def _validate_status(self) -> None:
        object.__setattr__(
            self,
            "status",
            _coerce_enum(self.status, ActorStatus, "status"),
        )

    def _validate_display_name(self) -> None:
        if not isinstance(self.display_name, str):
            raise ValueError(
                "display_name must be a non-empty string, "
                f"got {type(self.display_name).__name__}."
            )

        normalized = self.display_name.strip()
        if not normalized:
            raise ValueError(
                "display_name must be a non-empty string."
            )

        if normalized != self.display_name:
            object.__setattr__(self, "display_name", normalized)

    def _validate_guest_link(self) -> None:
        if self.actor_type is ActorType.GUEST and self.user_id is not None:
            raise ValueError(
                "Guest actors cannot be linked to a permanent user account."
            )
