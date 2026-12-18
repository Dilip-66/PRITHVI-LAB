"""Investigation session, classroom, and scoped access models.

Investigation sessions deliberately reuse the ``classroom_sessions``
persistence anchor (see migration 202611180001). These models describe
the extra investigation metadata and the scoped access credentials that
authorise group-level workspaces. They contain validation only.
"""

from dataclasses import dataclass
from datetime import datetime, timezone
from enum import Enum
from typing import TypeVar
from uuid import UUID

E = TypeVar("E", bound=Enum)


class InvestigationAccessMode(str, Enum):
    """How the investigation is accessed in the classroom."""

    SHARED_DEVICE = "shared_device"
    STUDENT_DEVICES = "student_devices"


class InvestigationStatus(str, Enum):
    """Lifecycle status of an investigation session.

    Stored in the ``classroom_sessions.status`` column. DRAFT sessions
    cannot be joined; PAUSED sessions preserve work but reject writes;
    CLOSED sessions are terminal.
    """

    DRAFT = "draft"
    ACTIVE = "active"
    PAUSED = "paused"
    CLOSED = "closed"
    EXPIRED = "expired"


class GroupRole(str, Enum):
    """Rotating PRD roles within a group investigation."""

    EXPERIMENTER = "experimenter"
    RECORDER = "recorder"
    OBSERVER = "observer"
    EXPLAINER = "explainer"


class CredentialType(str, Enum):
    """Kinds of scoped access we issue."""

    GROUP_ACCESS = "group_access"
    SHARED_DEVICE_ACCESS = "shared_device_access"


def _require_uuid(value: object, field_name: str) -> UUID:
    if not isinstance(value, UUID):
        raise ValueError(
            f"{field_name} must be a uuid.UUID instance, "
            f"got {type(value).__name__}."
        )

    return value


def _optional_uuid(value: object, field_name: str) -> UUID | None:
    if value is None:
        return None

    return _require_uuid(value, field_name)


def _require_aware(value: object, field_name: str) -> datetime:
    if not isinstance(value, datetime):
        raise ValueError(
            f"{field_name} must be a timezone-aware datetime, "
            f"got {type(value).__name__}."
        )

    if value.tzinfo is None or value.utcoffset() is None:
        raise ValueError(f"{field_name} must be timezone-aware.")

    return value


def _optional_aware(
    value: object,
    field_name: str,
) -> datetime | None:
    if value is None:
        return None

    return _require_aware(value, field_name)


def _require_non_empty_string(value: object, field_name: str) -> str:
    if not isinstance(value, str):
        raise ValueError(
            f"{field_name} must be a non-empty string, "
            f"got {type(value).__name__}."
        )

    normalized = value.strip()
    if not normalized:
        raise ValueError(f"{field_name} must be a non-empty string.")

    return normalized


def _coerce_enum(value: object, enum_type: type[E], field_name: str) -> E:
    if isinstance(value, enum_type):
        return value

    if isinstance(value, str):
        try:
            return enum_type(value)
        except ValueError:
            pass

    valid_values = ", ".join(repr(member.value) for member in enum_type)
    raise ValueError(
        f"{field_name} must be a valid {enum_type.__name__}; "
        f"valid values are: {valid_values}."
    )


@dataclass(frozen=True, slots=True)
class Classroom:
    """A persistent classroom owned by exactly one teacher actor."""

    classroom_id: UUID
    owner_actor_id: UUID
    name: str
    grade_level: str
    academic_year: str
    status: str
    created_at: datetime
    updated_at: datetime

    def __post_init__(self) -> None:
        object.__setattr__(
            self, "classroom_id", _require_uuid(self.classroom_id, "classroom_id")
        )
        object.__setattr__(
            self,
            "owner_actor_id",
            _require_uuid(self.owner_actor_id, "owner_actor_id"),
        )
        object.__setattr__(
            self, "name", _require_non_empty_string(self.name, "name")
        )
        object.__setattr__(
            self,
            "grade_level",
            _require_non_empty_string(self.grade_level, "grade_level"),
        )
        object.__setattr__(
            self,
            "academic_year",
            _require_non_empty_string(self.academic_year, "academic_year"),
        )
        status_value = _require_non_empty_string(
            self.status, "status"
        ).lower()
        if status_value not in {"active", "archived"}:
            raise ValueError("status must be 'active' or 'archived'.")
        object.__setattr__(self, "status", status_value)
        object.__setattr__(
            self,
            "created_at",
            _require_aware(self.created_at, "created_at"),
        )
        object.__setattr__(
            self,
            "updated_at",
            _require_aware(self.updated_at, "updated_at"),
        )


@dataclass(frozen=True, slots=True)
class InvestigationSession:
    """An investigation session persisted as a classroom session."""

    session_id: UUID
    owner_actor_id: UUID
    classroom_id: UUID | None
    title: str
    experiment_key: str
    experiment_version: str
    access_mode: InvestigationAccessMode
    status: InvestigationStatus
    join_code_hash: str
    created_at: datetime
    expires_at: datetime
    started_at: datetime | None = None
    paused_at: datetime | None = None
    closed_at: datetime | None = None
    access_epoch: int = 0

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
            "classroom_id",
            _optional_uuid(self.classroom_id, "classroom_id"),
        )
        object.__setattr__(
            self, "title", _require_non_empty_string(self.title, "title")
        )
        object.__setattr__(
            self,
            "experiment_key",
            _require_non_empty_string(self.experiment_key, "experiment_key"),
        )
        object.__setattr__(
            self,
            "experiment_version",
            _require_non_empty_string(
                self.experiment_version, "experiment_version"
            ),
        )
        object.__setattr__(
            self,
            "access_mode",
            _coerce_enum(self.access_mode, InvestigationAccessMode, "access_mode"),
        )
        object.__setattr__(
            self,
            "status",
            _coerce_enum(self.status, InvestigationStatus, "status"),
        )
        object.__setattr__(
            self,
            "join_code_hash",
            _require_non_empty_string(self.join_code_hash, "join_code_hash"),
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
            self, "started_at", _optional_aware(self.started_at, "started_at")
        )
        object.__setattr__(
            self, "paused_at", _optional_aware(self.paused_at, "paused_at")
        )
        object.__setattr__(
            self, "closed_at", _optional_aware(self.closed_at, "closed_at")
        )
        if (
            not isinstance(self.access_epoch, int)
            or isinstance(self.access_epoch, bool)
            or self.access_epoch < 0
        ):
            raise ValueError("access_epoch must be a non-negative integer.")

    def is_joinable(self, now: datetime | None = None) -> bool:
        current = now or datetime.now(timezone.utc)
        return (
            self.status is InvestigationStatus.ACTIVE
            and current < self.expires_at
        )


@dataclass(frozen=True, slots=True)
class GroupAccessCredential:
    """A per-group scoped credential record (hash stored only)."""

    credential_id: UUID
    session_id: UUID
    group_id: UUID
    credential_hash: str
    created_at: datetime
    revoked_at: datetime | None = None
    last_used_at: datetime | None = None

    def __post_init__(self) -> None:
        object.__setattr__(
            self,
            "credential_id",
            _require_uuid(self.credential_id, "credential_id"),
        )
        object.__setattr__(
            self, "session_id", _require_uuid(self.session_id, "session_id")
        )
        object.__setattr__(
            self, "group_id", _require_uuid(self.group_id, "group_id")
        )
        object.__setattr__(
            self,
            "credential_hash",
            _require_non_empty_string(self.credential_hash, "credential_hash"),
        )
        object.__setattr__(
            self,
            "created_at",
            _require_aware(self.created_at, "created_at"),
        )
        object.__setattr__(
            self, "revoked_at", _optional_aware(self.revoked_at, "revoked_at")
        )
        object.__setattr__(
            self,
            "last_used_at",
            _optional_aware(self.last_used_at, "last_used_at"),
        )

    def is_active(self) -> bool:
        return self.revoked_at is None


@dataclass(frozen=True, slots=True)
class WorkspaceState:
    """Server-authoritative shared-device workspace state."""

    session_id: UUID
    active_group_id: UUID | None
    locked: bool
    updated_at: datetime

    def __post_init__(self) -> None:
        object.__setattr__(
            self, "session_id", _require_uuid(self.session_id, "session_id")
        )
        object.__setattr__(
            self,
            "active_group_id",
            _optional_uuid(self.active_group_id, "active_group_id"),
        )
        if not isinstance(self.locked, bool):
            raise ValueError("locked must be a bool.")
        object.__setattr__(
            self,
            "updated_at",
            _require_aware(self.updated_at, "updated_at"),
        )


@dataclass(frozen=True, slots=True)
class RoleAssignment:
    """One session-scoped role assignment for a group member."""

    assignment_id: UUID
    session_id: UUID
    group_id: UUID
    actor_id: UUID
    role: GroupRole
    created_at: datetime

    def __post_init__(self) -> None:
        object.__setattr__(
            self,
            "assignment_id",
            _require_uuid(self.assignment_id, "assignment_id"),
        )
        object.__setattr__(
            self, "session_id", _require_uuid(self.session_id, "session_id")
        )
        object.__setattr__(
            self, "group_id", _require_uuid(self.group_id, "group_id")
        )
        object.__setattr__(
            self, "actor_id", _require_uuid(self.actor_id, "actor_id")
        )
        object.__setattr__(
            self, "role", _coerce_enum(self.role, GroupRole, "role")
        )
        object.__setattr__(
            self,
            "created_at",
            _require_aware(self.created_at, "created_at"),
        )
