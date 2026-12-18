"""Account-based classroom membership endpoints.

A classroom code grants membership only — it is never a login
credential and grants no teacher powers.
"""

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field

from app.api.dependencies import (
    StudentContext,
    get_current_student,
    get_unit_of_work,
)
from app.core.domain_errors import (
    ConflictError,
    NotFoundError,
    PermissionDeniedError,
)
from app.core.config import get_settings
from app.core.unit_of_work import UnitOfWork
from app.services.classroom_membership_application import (
    ClassroomMembershipApplicationService,
)

router = APIRouter(tags=["Student Membership"])


class JoinClassroomRequest(BaseModel):
    code: str = Field(min_length=6, max_length=8)


class ClassroomMembershipView(BaseModel):
    membership_id: str
    classroom_id: str
    name: str
    grade_level: str
    academic_year: str
    joined_at: str


@router.post("/classrooms/join")
def join_classroom(
    payload: JoinClassroomRequest,
    ctx: StudentContext = Depends(get_current_student),
    unit_of_work: UnitOfWork = Depends(get_unit_of_work),
) -> dict:
    if ctx.kind != "account":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Create a student account to join a classroom.",
        )

    settings = get_settings()
    if not settings.JOIN_CODE_PEPPER.strip():
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Classroom joining is not configured.",
        )

    service = ClassroomMembershipApplicationService(unit_of_work)
    try:
        result = service.join_classroom(ctx.actor, payload.code, settings.JOIN_CODE_PEPPER)
    except PermissionDeniedError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc
    except ConflictError as exc:
        raise HTTPException(status_code=status.HTTP_429_TOO_MANY_REQUESTS, detail=str(exc)) from exc
    except NotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc

    return {
        "membership_id": str(result.membership_id),
        "classroom_id": str(result.classroom_id),
        "name": result.classroom_name,
        "grade_level": result.grade_level,
        "joined_at": result.joined_at.isoformat(),
        "reactivated": result.reactivated,
    }


@router.get("/classrooms")
def list_student_classrooms(
    ctx: StudentContext = Depends(get_current_student),
    unit_of_work: UnitOfWork = Depends(get_unit_of_work),
) -> list[dict]:
    if ctx.kind != "account":
        return []

    service = ClassroomMembershipApplicationService(unit_of_work)
    return service.list_student_classrooms(ctx.actor)
