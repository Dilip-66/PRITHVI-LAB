"""API schemas for classroom sessions."""

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.models.classroom import (
    GroupMemberRole,
    SessionMemberRole,
    SessionStatus,
)


class ClassroomSessionCreateRequest(BaseModel):
    """Request to create a classroom session."""

    model_config = ConfigDict(extra="forbid")

    duration_minutes: int = Field(
        default=240,
        strict=True,
        ge=15,
        le=1440,
    )


class ClassroomSessionCreateResponse(BaseModel):
    """Response returned after creating or replaying a session."""

    session_id: UUID
    owner_actor_id: UUID
    join_code: str | None
    join_code_available: bool
    created_at: datetime
    expires_at: datetime
    status: SessionStatus


class ClassroomJoinRequest(BaseModel):
    """Request to join a classroom using its join code."""

    model_config = ConfigDict(extra="forbid")

    join_code: str = Field(
        strict=True,
        min_length=1,
        max_length=32,
    )


class ClassroomJoinResponse(BaseModel):
    """Safe response returned after joining a classroom."""

    session_id: UUID
    membership_id: UUID
    joined_at: datetime
    expires_at: datetime
    status: SessionStatus
    role: SessionMemberRole


class ClassroomGroupCreateRequest(BaseModel):
    """Request to create a classroom group."""

    model_config = ConfigDict(extra="forbid")

    name: str = Field(strict=True, min_length=1, max_length=80)


class ClassroomGroupRenameRequest(BaseModel):
    """Request to rename a classroom group."""

    model_config = ConfigDict(extra="forbid")

    name: str = Field(strict=True, min_length=1, max_length=80)


class ClassroomGroupAssignRequest(BaseModel):
    """Request to assign a student to a group."""

    model_config = ConfigDict(extra="forbid")

    student_actor_id: UUID


class ClassroomGroupMoveRequest(BaseModel):
    """Request to move a student between groups."""

    model_config = ConfigDict(extra="forbid")

    target_group_id: UUID


class ClassroomGroupMutationResponse(BaseModel):
    """Response returned after a group mutation."""

    data: dict
    replayed: bool


class ClassroomGroupListResponse(BaseModel):
    """Response listing groups and their memberships."""

    groups: list[dict]
