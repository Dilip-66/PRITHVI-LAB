"""Schemas for classrooms, investigation sessions, groups and results."""

from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field, field_validator


# ------------------------------------------------------------------ #
# Classrooms
# ------------------------------------------------------------------ #


class ClassroomCreateRequest(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    grade_level: str = Field(min_length=1, max_length=40)
    academic_year: str = Field(min_length=1, max_length=40)

    @field_validator("name", "grade_level", "academic_year")
    @classmethod
    def _strip(cls, value: str) -> str:
        stripped = value.strip()
        if not stripped:
            raise ValueError("Field cannot be blank.")
        return stripped


class ClassroomUpdateRequest(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=120)
    grade_level: str | None = Field(default=None, min_length=1, max_length=40)
    academic_year: str | None = Field(default=None, min_length=1, max_length=40)
    status: Literal["active", "archived"] | None = None


class ClassroomView(BaseModel):
    classroom_id: UUID
    name: str
    grade_level: str
    academic_year: str
    status: str
    created_at: datetime
    updated_at: datetime
    session_count: int = 0
    group_count: int = 0
    active_group_count: int = 0


# ------------------------------------------------------------------ #
# Investigation sessions
# ------------------------------------------------------------------ #

ExperimentKey = Literal[
    "simple-pendulum",
    "vernier-caliper",
    "vernier-micrometer",
    "micrometer",
]
AccessMode = Literal["shared_device", "student_devices"]
SessionStatus = Literal["draft", "active", "paused", "closed", "expired"]


class InvestigationSessionCreateRequest(BaseModel):
    classroom_id: UUID
    title: str = Field(min_length=1, max_length=160)
    access_mode: AccessMode
    experiment_key: ExperimentKey = "simple-pendulum"
    experiment_version: str = Field(default="1.0.0", min_length=1, max_length=40)
    # When null, groups and memberships are cloned from the classroom's
    # most recent investigation (if any). Pass an explicit list of group
    # names to create fresh empty groups; pass [] to start without groups.
    groups: list[str] | None = None
    length_m: float = Field(default=1.0, gt=0, le=10)
    gravity_m_s2: float = Field(default=9.81, gt=0, le=30)
    release_angle_deg: float = Field(default=10.0, gt=0, le=90)

    @field_validator("title")
    @classmethod
    def _strip_title(cls, value: str) -> str:
        stripped = value.strip()
        if not stripped:
            raise ValueError("Title cannot be blank.")
        return stripped

    @field_validator("groups")
    @classmethod
    def _validate_groups(cls, value: list[str] | None) -> list[str] | None:
        if value is None:
            return None
        cleaned: list[str] = []
        seen: set[str] = set()
        for name in value:
            stripped = name.strip()
            if not stripped:
                raise ValueError("Group names cannot be blank.")
            if len(stripped) > 80:
                raise ValueError("Group names must be at most 80 characters.")
            key = stripped.lower()
            if key in seen:
                raise ValueError(f"Duplicate group name: {stripped}.")
            seen.add(key)
            cleaned.append(stripped)
        if len(cleaned) > 40:
            raise ValueError("At most 40 groups per investigation.")
        return cleaned


class InvestigationSessionUpdateRequest(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=160)
    access_mode: AccessMode | None = None


class InvestigationSessionView(BaseModel):
    session_id: UUID
    classroom_id: UUID | None
    classroom_name: str | None = None
    title: str
    experiment_key: str
    experiment_version: str
    access_mode: str
    status: str
    created_at: datetime
    expires_at: datetime
    started_at: datetime | None
    paused_at: datetime | None
    closed_at: datetime | None
    group_count: int = 0
    submitted_count: int = 0
    reviewed_count: int = 0
    join_code: str | None = None  # only returned at creation/start
    group_codes: dict[str, str] = Field(default_factory=dict)


# ------------------------------------------------------------------ #
# Groups, members, roles
# ------------------------------------------------------------------ #


class GroupMemberView(BaseModel):
    actor_id: UUID
    display_name: str
    is_leader: bool = False
    role: str | None = None


class InvestigationGroupView(BaseModel):
    group_id: UUID
    name: str
    status: str
    member_count: int = 0
    members: list[GroupMemberView] = Field(default_factory=list)
    attempt_id: UUID | None = None
    attempt_status: str = "not_started"


class GroupCreateRequest(BaseModel):
    name: str = Field(min_length=1, max_length=80)


class GroupBulkCreateRequest(BaseModel):
    count: int = Field(ge=1, le=40)
    prefix: str = Field(default="Group", min_length=1, max_length=40)


class GroupRenameRequest(BaseModel):
    name: str = Field(min_length=1, max_length=80)


class MemberAddRequest(BaseModel):
    display_name: str = Field(min_length=1, max_length=80)

    @field_validator("display_name")
    @classmethod
    def _strip(cls, value: str) -> str:
        stripped = value.strip()
        if not stripped:
            raise ValueError("Name cannot be blank.")
        return stripped


class DistributeStudentsRequest(BaseModel):
    names: list[str] = Field(min_length=1, max_length=400)
    group_size: int = Field(default=4, ge=1, le=12)

    @field_validator("names")
    @classmethod
    def _clean(cls, value: list[str]) -> list[str]:
        cleaned: list[str] = []
        for name in value:
            stripped = name.strip()
            if not stripped:
                raise ValueError("Names cannot be blank.")
            if len(stripped) > 80:
                raise ValueError("Names must be at most 80 characters.")
            cleaned.append(stripped)
        return cleaned


class RoleAssignmentInput(BaseModel):
    actor_id: UUID
    role: Literal["experimenter", "recorder", "observer", "explainer"]


class RoleAssignRequest(BaseModel):
    assignments: list[RoleAssignmentInput] = Field(default_factory=list)


class RoleRotateRequest(BaseModel):
    # Number of member positions to rotate roles forward. Defaults to 1.
    steps: int = Field(default=1, ge=1, le=11)


class GroupCodesView(BaseModel):
    session_id: UUID
    join_code: str | None = None
    group_codes: dict[str, str] = Field(default_factory=dict)


# ------------------------------------------------------------------ #
# Shared device
# ------------------------------------------------------------------ #


class SharedDeviceActivateRequest(BaseModel):
    group_id: UUID


class SharedDeviceStateView(BaseModel):
    session_id: UUID
    active_group_id: UUID | None
    active_group_name: str | None = None
    locked: bool
    updated_at: datetime


class SharedDeviceTokenView(BaseModel):
    session_id: UUID
    group_id: UUID
    group_name: str
    token: str
    attempt_id: UUID


# ------------------------------------------------------------------ #
# Progress / live monitor
# ------------------------------------------------------------------ #


class GroupProgressView(BaseModel):
    group_id: UUID
    group_name: str
    member_count: int
    attempt_id: UUID | None
    attempt_status: str  # not_started | draft | in_progress | submitted | reviewed
    stage: str
    revision_number: int | None = None
    prediction_saved: bool = False
    trial_count: int = 0
    explanation_saved: bool = False
    submitted_at: datetime | None = None
    last_activity_at: datetime | None = None
    review_decision: str | None = None


class SessionProgressView(BaseModel):
    session_id: UUID
    status: str
    access_mode: str
    active_group_id: UUID | None = None
    groups: list[GroupProgressView]
    total_groups: int
    submitted_count: int
    reviewed_count: int
    completion_percent: int


# ------------------------------------------------------------------ #
# Results
# ------------------------------------------------------------------ #


class GroupResultRow(BaseModel):
    group_id: UUID
    group_name: str
    attempt_id: UUID | None
    attempt_status: str
    predicted_period_s: float | None = None
    theoretical_period_s: float | None = None
    average_period_s: float | None = None
    trial_count: int = 0
    percentage_error_percent: float | None = None
    prediction_percentage_error_percent: float | None = None
    explanation_saved: bool = False
    review_decision: str | None = None
    reviewed_revision_number: int | None = None


class SessionResultsView(BaseModel):
    session_id: UUID
    title: str
    classroom_name: str | None = None
    experiment_key: str
    experiment_version: str
    access_mode: str
    status: str
    started_at: datetime | None
    closed_at: datetime | None
    total_groups: int
    started_groups: int
    submitted_groups: int
    accepted_groups: int
    returned_groups: int
    rejected_groups: int
    pending_reviews: int
    groups: list[GroupResultRow]


# ------------------------------------------------------------------ #
# Teacher overview
# ------------------------------------------------------------------ #


class RecentInvestigationView(BaseModel):
    session_id: UUID
    title: str
    classroom_name: str | None = None
    status: str
    access_mode: str
    group_count: int
    submitted_count: int
    completion_percent: int
    pending_review_count: int
    updated_at: datetime


class PendingReviewView(BaseModel):
    experiment_id: UUID
    session_id: UUID
    session_title: str
    classroom_name: str | None = None
    group_id: UUID
    group_name: str
    submitted_at: datetime | None = None
    revision_number: int


class TeacherOverviewView(BaseModel):
    teacher_name: str
    active_investigations: int
    total_classrooms: int
    total_groups: int
    pending_reviews: int
    reviewed_submissions: int
    completed_investigations: int
    recent_investigations: list[RecentInvestigationView]
    pending_review_items: list[PendingReviewView]
