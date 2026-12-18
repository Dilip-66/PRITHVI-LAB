"""Shared Equipment Resource Network — domain models.

A catalogue product and a physical kit are different assets. This
module holds the enums and the centralised booking state machine.
"""

from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from uuid import UUID


class EquipmentSubject(str, Enum):
    PHYSICS = "physics"
    CHEMISTRY = "chemistry"
    MATHEMATICS = "mathematics"


class KitCondition(str, Enum):
    NEW = "new"
    GOOD = "good"
    FAIR = "fair"
    DAMAGED = "damaged"
    UNSAFE = "unsafe"


class InspectionStatus(str, Enum):
    PENDING = "pending"
    PASSED = "passed"
    FAILED = "failed"
    EXPIRED = "expired"


class OperationalStatus(str, Enum):
    ACTIVE = "active"
    MAINTENANCE = "maintenance"
    RETIRED = "retired"


class MembershipStatus(str, Enum):
    ACTIVE = "active"
    REMOVED = "removed"


class SchoolRole(str, Enum):
    TEACHER = "teacher"
    ADMIN = "admin"


class HubRole(str, Enum):
    OPERATOR = "operator"
    MANAGER = "manager"


class BookingStatus(str, Enum):
    REQUESTED = "requested"
    UNDER_REVIEW = "under_review"
    ALTERNATIVE_PROPOSED = "alternative_proposed"
    APPROVED = "approved"
    REJECTED = "rejected"
    PREPARING = "preparing"
    READY_FOR_COLLECTION = "ready_for_collection"
    DISPATCHED = "dispatched"
    RECEIVED = "received"
    IN_USE = "in_use"
    RETURN_REQUESTED = "return_requested"
    RETURN_IN_TRANSIT = "return_in_transit"
    RETURNED = "returned"
    INSPECTION_PENDING = "inspection_pending"
    COMPLETED = "completed"
    CANCELLED = "cancelled"
    EXCEPTION = "exception"


# Centralised server-side state machine. No generic status mutation.
ALLOWED_TRANSITIONS: dict[BookingStatus, frozenset[BookingStatus]] = {
    BookingStatus.REQUESTED: frozenset({
        BookingStatus.UNDER_REVIEW,
        BookingStatus.REJECTED,
        BookingStatus.CANCELLED,
    }),
    BookingStatus.UNDER_REVIEW: frozenset({
        BookingStatus.APPROVED,
        BookingStatus.REJECTED,
        BookingStatus.ALTERNATIVE_PROPOSED,
        BookingStatus.CANCELLED,
    }),
    BookingStatus.ALTERNATIVE_PROPOSED: frozenset({
        BookingStatus.REQUESTED,
        BookingStatus.CANCELLED,
    }),
    BookingStatus.APPROVED: frozenset({
        BookingStatus.PREPARING,
        BookingStatus.CANCELLED,
    }),
    BookingStatus.PREPARING: frozenset({
        BookingStatus.READY_FOR_COLLECTION,
        BookingStatus.EXCEPTION,
    }),
    BookingStatus.READY_FOR_COLLECTION: frozenset({
        BookingStatus.DISPATCHED,
        BookingStatus.RECEIVED,
        BookingStatus.EXCEPTION,
    }),
    BookingStatus.DISPATCHED: frozenset({
        BookingStatus.RECEIVED,
        BookingStatus.EXCEPTION,
    }),
    BookingStatus.RECEIVED: frozenset({
        BookingStatus.IN_USE,
        BookingStatus.RETURN_REQUESTED,
        BookingStatus.EXCEPTION,
    }),
    BookingStatus.IN_USE: frozenset({
        BookingStatus.RETURN_REQUESTED,
        BookingStatus.EXCEPTION,
    }),
    BookingStatus.RETURN_REQUESTED: frozenset({
        BookingStatus.RETURN_IN_TRANSIT,
        BookingStatus.RETURNED,
        BookingStatus.EXCEPTION,
    }),
    BookingStatus.RETURN_IN_TRANSIT: frozenset({
        BookingStatus.RETURNED,
        BookingStatus.EXCEPTION,
    }),
    BookingStatus.RETURNED: frozenset({
        BookingStatus.INSPECTION_PENDING,
    }),
    BookingStatus.INSPECTION_PENDING: frozenset({
        BookingStatus.COMPLETED,
        BookingStatus.EXCEPTION,
    }),
    # Terminal states.
    BookingStatus.REJECTED: frozenset(),
    BookingStatus.CANCELLED: frozenset(),
    BookingStatus.COMPLETED: frozenset(),
    BookingStatus.EXCEPTION: frozenset({BookingStatus.RETURNED, BookingStatus.CANCELLED, BookingStatus.COMPLETED}),
}

# Transitions that place a booking into a confirmed (inventory-reserving) state.
CONFIRMED_STATUSES: frozenset[BookingStatus] = frozenset({
    BookingStatus.APPROVED,
    BookingStatus.PREPARING,
    BookingStatus.READY_FOR_COLLECTION,
    BookingStatus.DISPATCHED,
    BookingStatus.RECEIVED,
    BookingStatus.IN_USE,
    BookingStatus.RETURN_REQUESTED,
    BookingStatus.RETURN_IN_TRANSIT,
})


class InvalidBookingTransitionError(ValueError):
    """Raised when a booking attempts a disallowed state change."""


def ensure_booking_transition(
    current: BookingStatus,
    target: BookingStatus,
) -> None:
    allowed = ALLOWED_TRANSITIONS.get(current, frozenset())
    if target not in allowed:
        raise InvalidBookingTransitionError(
            f"A booking in status '{current.value}' cannot move to "
            f"'{target.value}'."
        )


@dataclass(frozen=True, slots=True)
class Hub:
    hub_id: UUID
    cluster_id: UUID | None
    name: str
    address: dict
    is_active: bool
    created_at: datetime
    updated_at: datetime


@dataclass(frozen=True, slots=True)
class School:
    school_id: UUID
    cluster_id: UUID | None
    name: str
    address: dict
    is_active: bool
    created_at: datetime
    updated_at: datetime


@dataclass(frozen=True, slots=True)
class EquipmentKit:
    kit_id: UUID
    kit_code: str
    catalogue_code: str
    name: str
    description: str
    subject: EquipmentSubject
    grade_min: int | None
    grade_max: int | None
    supported_experiments: list[str]
    safety_requirements: list[str]
    operating_instructions: list[str]
    tags: list[str]
    hub_id: UUID
    condition: KitCondition
    inspection_status: InspectionStatus
    operational_status: OperationalStatus
    next_available_at: datetime | None
    is_demo: bool
    created_at: datetime
    updated_at: datetime


@dataclass(frozen=True, slots=True)
class EquipmentComponent:
    component_id: UUID
    kit_id: UUID
    component_code: str
    name: str
    quantity_expected: int
    quantity_present: int
    condition: KitCondition
    is_safety_critical: bool
    notes: str | None


@dataclass(frozen=True, slots=True)
class EquipmentBooking:
    booking_id: UUID
    booking_reference: str
    kit_id: UUID
    school_id: UUID
    requested_by: UUID
    assigned_teacher_id: UUID | None
    experiment_id: str | None
    purpose: str
    start_at: datetime
    end_at: datetime
    groups_count: int
    delivery_method: str
    delivery_location_id: UUID | None
    contact_person: str
    special_requirements: str | None
    safety_acknowledged: bool
    status: BookingStatus
    hub_notes: str | None
    cancellation_reason: str | None
    version: int
    created_at: datetime
    updated_at: datetime
