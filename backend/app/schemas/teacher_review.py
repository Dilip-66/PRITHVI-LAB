"""Schemas for student access and teacher review endpoints."""

from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field

from app.schemas.investigation import InvestigationGroupView


# ------------------------------------------------------------------ #
# Student access
# ------------------------------------------------------------------ #


class JoinRequest(BaseModel):
    session_code: str = Field(min_length=1, max_length=32)


class JoinView(BaseModel):
    """Minimal join acknowledgement; reveals no roster data."""

    session_id: UUID
    title: str
    experiment_key: str
    experiment_version: str
    access_mode: str
    status: str


class AuthorizeGroupRequest(BaseModel):
    session_code: str = Field(min_length=1, max_length=32)
    group_code: str = Field(min_length=1, max_length=32)


class GroupAccessView(BaseModel):
    session_id: UUID
    title: str
    experiment_key: str
    experiment_version: str
    access_mode: str
    token: str
    attempt_id: UUID | None
    group: InvestigationGroupView


class StudentMeView(BaseModel):
    session_id: UUID
    title: str
    experiment_key: str
    experiment_version: str
    access_mode: str
    status: str
    attempt_id: UUID | None
    group: InvestigationGroupView


# ------------------------------------------------------------------ #
# Teacher review
# ------------------------------------------------------------------ #


class ReviewQueueItem(BaseModel):
    experiment_id: UUID
    session_id: UUID
    session_title: str
    classroom_name: str | None = None
    group_id: UUID
    group_name: str
    submitted_at: datetime | None = None
    revision_number: int
    attempt_status: str
    latest_decision: str | None = None


class ReviewDetailView(BaseModel):
    experiment_id: UUID
    session_id: UUID
    session_title: str
    classroom_name: str | None = None
    group_id: UUID
    group_name: str
    members: list[dict]
    revision_number: int
    attempt_status: str
    submitted_at: datetime | None = None
    explanation: str | None = None
    prediction: dict | None = None
    theory: dict | None = None
    simulation: dict | None = None
    trials: list[dict]
    results: dict | None = None
    revisions: list[dict]
    reviews: list[dict]


class ReviewDecisionRequest(BaseModel):
    decision: Literal["accepted", "returned_for_correction", "rejected"]
    feedback: str = Field(min_length=1, max_length=4000)
    # Optional guard: the revision the teacher reviewed. When provided,
    # the decision is rejected if the attempt has moved on since.
    expected_revision_number: int | None = Field(default=None, ge=1)


class ReviewDecisionView(BaseModel):
    review_id: UUID
    experiment_id: UUID
    decision: str
    feedback: str
    reviewed_revision_number: int | None
    created_at: datetime
    attempt_status: str
