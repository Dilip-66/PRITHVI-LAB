"""Student learning portal — read-only projections.

All data is derived from the existing investigation domain model.
Every endpoint requires the authenticated student/group pass resolved
by get_current_student; no client-supplied ids are trusted.
"""

from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.api.dependencies import (
    StudentContext,
    get_current_student,
    get_unit_of_work,
)
from app.core.domain_errors import NotFoundError
from app.core.unit_of_work import UnitOfWork
from app.services.student_portal_application import (
    StudentPortalApplicationService,
)

router = APIRouter(tags=["Student Portal"])


def _handle(exc: Exception) -> HTTPException:
    if isinstance(exc, NotFoundError):
        return HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))
    return HTTPException(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        detail="An unexpected error occurred.",
    )


def _service(unit_of_work: UnitOfWork) -> StudentPortalApplicationService:
    return StudentPortalApplicationService(unit_of_work)


@router.get("/me")
def student_me(
    ctx: StudentContext = Depends(get_current_student),
    unit_of_work: UnitOfWork = Depends(get_unit_of_work),
) -> dict:
    try:
        return _service(unit_of_work).me(ctx)
    except Exception as exc:
        raise _handle(exc) from exc


@router.get("/dashboard")
def student_dashboard(
    ctx: StudentContext = Depends(get_current_student),
    unit_of_work: UnitOfWork = Depends(get_unit_of_work),
) -> dict:
    try:
        return _service(unit_of_work).dashboard(ctx)
    except Exception as exc:
        raise _handle(exc) from exc


@router.get("/experiments")
def student_experiments(
    subject: Literal["physics", "chemistry", "mathematics"] | None = Query(default=None),
    grade: int | None = Query(default=None, ge=8, le=10),
    topic: str | None = None,
    search: str | None = None,
    assigned_only: bool = False,
    ctx: StudentContext = Depends(get_current_student),
    unit_of_work: UnitOfWork = Depends(get_unit_of_work),
) -> list[dict]:
    try:
        return _service(unit_of_work).list_experiments(
            ctx,
            subject=subject,
            grade=grade,
            topic=topic,
            search=search,
            assigned_only=assigned_only,
        )
    except Exception as exc:
        raise _handle(exc) from exc


@router.get("/experiments/{experiment_id}")
def student_experiment(
    experiment_id: str,
    ctx: StudentContext = Depends(get_current_student),
    unit_of_work: UnitOfWork = Depends(get_unit_of_work),
) -> dict:
    try:
        return _service(unit_of_work).get_experiment(ctx, experiment_id)
    except Exception as exc:
        raise _handle(exc) from exc


@router.get("/assignments")
def student_assignments(
    ctx: StudentContext = Depends(get_current_student),
    unit_of_work: UnitOfWork = Depends(get_unit_of_work),
) -> list[dict]:
    return _service(unit_of_work).list_assignments(ctx)


@router.get("/assignments/{assignment_id}")
def student_assignment(
    assignment_id: str,
    ctx: StudentContext = Depends(get_current_student),
    unit_of_work: UnitOfWork = Depends(get_unit_of_work),
) -> dict:
    try:
        return _service(unit_of_work).get_assignment(ctx, assignment_id)
    except Exception as exc:
        raise _handle(exc) from exc


@router.get("/progress")
def student_progress(
    ctx: StudentContext = Depends(get_current_student),
    unit_of_work: UnitOfWork = Depends(get_unit_of_work),
) -> dict:
    try:
        return _service(unit_of_work).progress(ctx)
    except Exception as exc:
        raise _handle(exc) from exc


@router.get("/resources")
def student_resources(
    subject: Literal["physics", "chemistry", "mathematics"] | None = Query(default=None),
    grade: int | None = Query(default=None, ge=8, le=10),
    search: str | None = None,
    ctx: StudentContext = Depends(get_current_student),
    unit_of_work: UnitOfWork = Depends(get_unit_of_work),
) -> list[dict]:
    return _service(unit_of_work).list_resources(ctx, subject=subject, grade=grade, search=search)
