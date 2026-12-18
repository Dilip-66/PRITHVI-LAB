"""Immutable classroom domain models for PRITHVI LAB.

These models describe session ownership, session membership, groups,
group membership, and explicit teacher-review authorization. They contain
domain rules and validation only; persistence and authentication remain
outside this layer.
"""

from dataclasses import dataclass
from datetime import datetime, timezone
from enum import Enum
from typing import TypeVar
from uuid import UUID


E = TypeVar("E", bound=Enum)


class SessionStatus(str, Enum):
    """Lifecycle status of a classroom session."""

    DRAFT = "draft"
    ACTIVE = "active"
    PAUSED = "paused"
    CLOSED = "closed"
    EXPIRED = "expired"


class SessionMemberRole(str, Enum):
    """The role an actor holds inside a classroom session."""

    OWNER = "owner"
    PARTICIPANT = "participant"


class GroupStatus(str, Enum):
    """Lifecycle status of a classroom group."""

    ACTIVE = "active"
    ARCHIVED = "archived"


class GroupMemberRole(str, Enum):
    """The role an actor holds inside a classroom group."""

    LEADER = "leader"
    MEMBER = "member"


def _require_aware(value: object, field_name: str) -> datetime:
    """Return a timezone-aware datetime or raise a clear ValueError."""
    if not isinstance(value, datetime):
        raise ValueError(
            f"{field_name} must be a timezone-aware datetime, "
            f"got {type(value).__name__}."
        )

    if value.tzinfo is None or value.utcoffset() is None:
        raise ValueError(
            f"{field_name} must be timezone-aware."
        )

    return value


def _optional_aware(
    value: object,
    field_name: str,
) -> datetime | None:
    """Validate an optional timezone-aware datetime."""
    if value is None:
        return None

    return _require_aware(value, field_name)


def _require_uuid(value: object, field_name: str) -> UUID:
    """Return a UUID or raise a clear ValueError."""
    if not isinstance(value, UUID):
        raise ValueError(
            f"{field_name} must be a uuid.UUID instance, "
            f"got {type(value).__name__}."
        )

    return value


def _optional_uuid(value: object, field_name: str) -> UUID | None:
    """Validate an optional UUID."""
    if value is None:
        return None

    return _require_uuid(value, field_name)


def _require_non_empty_string(value: object, field_name: str) -> str:
    """Return a stripped non-empty string or raise a clear ValueError."""
    if not isinstance(value, str):
        raise ValueError(
            f"{field_name} must be a non-empty string, "
            f"got {type(value).__name__}."
        )

    normalized = value.strip()
    if not normalized:
        raise ValueError(f"{field_name} must be a non-empty string.")

    return normalized


def _require_bool(value: object, field_name: str) -> bool:
    """Return a strict bool or raise a clear ValueError."""
    if not isinstance(value, bool):
        raise ValueError(
            f"{field_name} must be a bool, "
            f"got {type(value).__name__}."
        )

    return value


def _coerce_enum(value: object, enum_type: type[E], field_name: str) -> E:
    """Coerce an enum member or matching string, rejecting other values."""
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


def _current_time() -> datetime:
    return datetime.now(timezone.utc)


@dataclass(frozen=True, slots=True)
class ClassroomSession:
    """A classroom session owned by exactly one teacher actor.

    The raw join code is never stored here. Only the join-code digest is
    part of the domain and persistence contract.
    """

    session_id: UUID
    owner_actor_id: UUID
    join_code_hash: str
    created_at: datetime
    expires_at: datetime
    status: SessionStatus = SessionStatus.ACTIVE
    closed_at: datetime | None = None

    def __post_init__(self) -> None:
        object.__setattr__(
            self, "session_id", _require_uuid(self.session_id, "session_id")
        )
        object.__setattr__(
            self,
            "owner_actor_id",
            _require_uuid(self.owner_actor_id, "owner_actor_id"),
        )
        object.__setattr__(
            self,
            "join_code_hash",
            _require_non_empty_string(
                self.join_code_hash, "join_code_hash"
            ),
        )
        object.__setattr__(
            self,
            "created_at",
            _require_aware(self.created_at, "created_at"),
        )
        object.__setattr__(
            self,
            "expires_at",
            _require_aware(self.expires_at, "expires_at"),
        )
        object.__setattr__(
            self,
            "status",
            _coerce_enum(self.status, SessionStatus, "status"),
        )
        object.__setattr__(
            self,
            "closed_at",
            _optional_aware(self.closed_at, "closed_at"),
        )

        if self.expires_at <= self.created_at:
            raise ValueError(
                "expires_at must be after created_at."
            )

        if (
            self.closed_at is not None
            and self.closed_at < self.created_at
        ):
            raise ValueError(
                "closed_at cannot precede created_at."
            )

    def is_expired(self, now: datetime | None = None) -> bool:
        """Return whether the session has reached its expiration time."""
        current = _current_time() if now is None else _require_aware(
            now, "now"
        )
        return current >= self.expires_at

    def is_joinable(self, now: datetime | None = None) -> bool:
        """Return whether an active session can be joined at ``now``.

        Joining is permitted only while the stored status is ACTIVE and
        the current time is strictly before ``expires_at``. The boundary
        moment itself is already expired.
        """
        current = _current_time() if now is None else _require_aware(
            now, "now"
        )
        return (
            self.status is SessionStatus.ACTIVE
            and current < self.expires_at
        )


@dataclass(frozen=True, slots=True)
class SessionMembership:
    """An actor's membership inside a classroom session."""

    membership_id: UUID
    session_id: UUID
    actor_id: UUID
    joined_at: datetime
    role: SessionMemberRole = SessionMemberRole.PARTICIPANT
    is_active: bool = True

    def __post_init__(self) -> None:
        object.__setattr__(
            self,
            "membership_id",
            _require_uuid(self.membership_id, "membership_id"),
        )
        object.__setattr__(
            self,
            "session_id",
            _require_uuid(self.session_id, "session_id"),
        )
        object.__setattr__(
            self,
            "actor_id",
            _require_uuid(self.actor_id, "actor_id"),
        )
        object.__setattr__(
            self,
            "joined_at",
            _require_aware(self.joined_at, "joined_at"),
        )
        object.__setattr__(
            self,
            "role",
            _coerce_enum(
                self.role, SessionMemberRole, "role"
            ),
        )
        object.__setattr__(
            self,
            "is_active",
            _require_bool(self.is_active, "is_active"),
        )


@dataclass(frozen=True, slots=True)
class ClassroomGroup:
    """A group belonging to exactly one classroom session."""

    group_id: UUID
    session_id: UUID
    name: str
    created_at: datetime
    status: GroupStatus = GroupStatus.ACTIVE
    archived_at: datetime | None = None

    def __post_init__(self) -> None:
        object.__setattr__(
            self, "group_id", _require_uuid(self.group_id, "group_id")
        )
        object.__setattr__(
            self,
            "session_id",
            _require_uuid(self.session_id, "session_id"),
        )
        object.__setattr__(
            self,
            "name",
            _require_non_empty_string(self.name, "name"),
        )
        object.__setattr__(
            self,
            "created_at",
            _require_aware(self.created_at, "created_at"),
        )
        object.__setattr__(
            self,
            "status",
            _coerce_enum(self.status, GroupStatus, "status"),
        )
        object.__setattr__(
            self,
            "archived_at",
            _optional_aware(self.archived_at, "archived_at"),
        )

        if (
            self.archived_at is not None
            and self.archived_at < self.created_at
        ):
            raise ValueError(
                "archived_at cannot precede created_at."
            )

    def accepts_new_members(self) -> bool:
        """Only active groups can accept new members."""
        return self.status is GroupStatus.ACTIVE


@dataclass(frozen=True, slots=True)
class GroupMembership:
    """An actor's explicit membership inside a classroom group."""

    membership_id: UUID
    group_id: UUID
    session_id: UUID
    actor_id: UUID
    joined_at: datetime
    role: GroupMemberRole = GroupMemberRole.MEMBER
    is_active: bool = True

    def __post_init__(self) -> None:
        object.__setattr__(
            self,
            "membership_id",
            _require_uuid(self.membership_id, "membership_id"),
        )
        object.__setattr__(
            self,
            "group_id",
            _require_uuid(self.group_id, "group_id"),
        )
        object.__setattr__(
            self,
            "session_id",
            _require_uuid(self.session_id, "session_id"),
        )
        object.__setattr__(
            self,
            "actor_id",
            _require_uuid(self.actor_id, "actor_id"),
        )
        object.__setattr__(
            self,
            "joined_at",
            _require_aware(self.joined_at, "joined_at"),
        )
        object.__setattr__(
            self,
            "role",
            _coerce_enum(self.role, GroupMemberRole, "role"),
        )
        object.__setattr__(
            self,
            "is_active",
            _require_bool(self.is_active, "is_active"),
        )


@dataclass(frozen=True, slots=True)
class TeacherReviewGrant:
    """Explicit authorization for one teacher to review session work.

    A grant is scoped to a single session and optionally to a single
    experiment. ``experiment_id is None`` means the grant covers any
    experiment within the granted session. Session ownership alone never
    creates a review grant.
    """

    grant_id: UUID
    teacher_actor_id: UUID
    session_id: UUID
    granted_at: datetime
    experiment_id: UUID | None = None
    revoked_at: datetime | None = None

    def __post_init__(self) -> None:
        object.__setattr__(
            self, "grant_id", _require_uuid(self.grant_id, "grant_id")
        )
        object.__setattr__(
            self,
            "teacher_actor_id",
            _require_uuid(self.teacher_actor_id, "teacher_actor_id"),
        )
        object.__setattr__(
            self,
            "session_id",
            _require_uuid(self.session_id, "session_id"),
        )
        object.__setattr__(
            self,
            "granted_at",
            _require_aware(self.granted_at, "granted_at"),
        )
        object.__setattr__(
            self,
            "experiment_id",
            _optional_uuid(self.experiment_id, "experiment_id"),
        )
        object.__setattr__(
            self,
            "revoked_at",
            _optional_aware(self.revoked_at, "revoked_at"),
        )

        if (
            self.revoked_at is not None
            and self.revoked_at < self.granted_at
        ):
            raise ValueError(
                "revoked_at cannot precede granted_at."
            )

    def is_active(self) -> bool:
        """A grant stops being active as soon as it is revoked."""
        return self.revoked_at is None


class MembershipStatus(str, Enum):
    """Lifecycle status of a classroom membership."""

    ACTIVE = "active"
    REMOVED = "removed"


@dataclass(frozen=True, slots=True)
class ClassroomMembership:
    """A student account's membership in a persistent classroom.

    Membership is created when a student joins with the teacher's
    classroom code. It grants only "this classroom appears in your
    workspace" — permissions for sessions, groups and reviews keep their
    own scoped checks. Teachers revoke membership by flipping status.
    """

    membership_id: UUID
    classroom_id: UUID
    actor_id: UUID
    role: str
    status: MembershipStatus
    joined_at: datetime
    removed_at: datetime | None = None

    def __post_init__(self) -> None:
        object.__setattr__(
            self,
            "membership_id",
            _require_uuid(self.membership_id, "membership_id"),
        )
        object.__setattr__(
            self,
            "classroom_id",
            _require_uuid(self.classroom_id, "classroom_id"),
        )
        object.__setattr__(
            self,
            "actor_id",
            _require_uuid(self.actor_id, "actor_id"),
        )
        if self.role != "student":
            raise ValueError("A classroom membership role must be 'student'.")
        object.__setattr__(
            self,
            "status",
            _coerce_enum(self.status, MembershipStatus, "status"),
        )
        object.__setattr__(
            self,
            "joined_at",
            _require_aware(self.joined_at, "joined_at"),
        )
        object.__setattr__(
            self,
            "removed_at",
            _optional_aware(self.removed_at, "removed_at"),
        )

    @property
    def is_active(self) -> bool:
        return self.status is MembershipStatus.ACTIVE
