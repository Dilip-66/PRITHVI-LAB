"""Immutable teacher-review records for PRITHVI LAB.

Reviews are explicit human decisions. They are never inferred or produced
by automated high-stakes grading.
"""

from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from typing import TypeVar
from uuid import UUID


E = TypeVar("E", bound=Enum)


class ReviewDecision(str, Enum):
    """An explicit teacher decision about submitted experiment evidence."""

    APPROVED = "approved"
    NEEDS_REVISION = "needs_revision"
    FEEDBACK_ONLY = "feedback_only"
    # Classroom-investigation decisions (preferred for new reviews).
    ACCEPTED = "accepted"
    RETURNED_FOR_CORRECTION = "returned_for_correction"
    REJECTED = "rejected"


def _require_uuid(value: object, field_name: str) -> UUID:
    if not isinstance(value, UUID):
        raise ValueError(
            f"{field_name} must be a uuid.UUID instance, "
            f"got {type(value).__name__}."
        )

    return value


def _require_aware(value: object, field_name: str) -> datetime:
    if not isinstance(value, datetime):
        raise ValueError(
            f"{field_name} must be a timezone-aware datetime, "
            f"got {type(value).__name__}."
        )

    if value.tzinfo is None or value.utcoffset() is None:
        raise ValueError(f"{field_name} must be timezone-aware.")

    return value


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

    valid_values = ", ".join(
        repr(member.value) for member in enum_type
    )
    raise ValueError(
        f"{field_name} must be a valid {enum_type.__name__}; "
        f"valid values are: {valid_values}."
    )


@dataclass(frozen=True, slots=True)
class TeacherReview:
    """A preserved, explicit teacher review of an experiment."""

    review_id: UUID
    experiment_id: UUID
    reviewer_actor_id: UUID
    decision: ReviewDecision
    feedback: str
    created_at: datetime
    reviewed_revision_number: int | None = None

    def __post_init__(self) -> None:
        object.__setattr__(
            self,
            "review_id",
            _require_uuid(self.review_id, "review_id"),
        )
        object.__setattr__(
            self,
            "experiment_id",
            _require_uuid(self.experiment_id, "experiment_id"),
        )
        object.__setattr__(
            self,
            "reviewer_actor_id",
            _require_uuid(
                self.reviewer_actor_id, "reviewer_actor_id"
            ),
        )
        object.__setattr__(
            self,
            "decision",
            _coerce_enum(self.decision, ReviewDecision, "decision"),
        )
        object.__setattr__(
            self,
            "feedback",
            _require_non_empty_string(self.feedback, "feedback"),
        )
        object.__setattr__(
            self,
            "created_at",
            _require_aware(self.created_at, "created_at"),
        )
        if self.reviewed_revision_number is not None:
            revision = self.reviewed_revision_number
            if (
                not isinstance(revision, int)
                or isinstance(revision, bool)
                or revision <= 0
            ):
                raise ValueError(
                    "reviewed_revision_number must be a positive integer."
                )
