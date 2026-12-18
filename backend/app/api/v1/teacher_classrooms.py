"""Persistent classroom routes for teachers."""

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status

from app.api.dependencies import get_current_teacher, get_unit_of_work
from app.core.domain_errors import NotFoundError, PermissionDeniedError
from app.core.unit_of_work import UnitOfWork
from app.models.identity import Actor
from app.schemas.investigation import (
    ClassroomCreateRequest,
    ClassroomUpdateRequest,
    ClassroomView,
)
from app.services.classroom_application import ClassroomApplicationService
from app.services.classroom_results_application import (
    ClassroomResultsApplicationService,
)

router = APIRouter(tags=["Classrooms"])


@router.get("", response_model=list[ClassroomView])
def list_classrooms(
    actor: Actor = Depends(get_current_teacher),
    unit_of_work: UnitOfWork = Depends(get_unit_of_work),
) -> list[ClassroomView]:
    service = ClassroomApplicationService(unit_of_work)
    results = []
    for classroom, counts in service.list_classrooms(actor):
        results.append(
            ClassroomView(
                classroom_id=classroom.classroom_id,
                name=classroom.name,
                grade_level=classroom.grade_level,
                academic_year=classroom.academic_year,
                status=classroom.status,
                created_at=classroom.created_at,
                updated_at=classroom.updated_at,
                session_count=counts["session_count"],
                group_count=counts["group_count"],
                active_group_count=counts["active_group_count"],
            )
        )
    return results


@router.post("", status_code=status.HTTP_201_CREATED, response_model=ClassroomView)
def create_classroom(
    payload: ClassroomCreateRequest,
    actor: Actor = Depends(get_current_teacher),
    unit_of_work: UnitOfWork = Depends(get_unit_of_work),
) -> ClassroomView:
    service = ClassroomApplicationService(unit_of_work)
    classroom = service.create_classroom(
        actor,
        name=payload.name,
        grade_level=payload.grade_level,
        academic_year=payload.academic_year,
    )
    return ClassroomView(
        classroom_id=classroom.classroom_id,
        name=classroom.name,
        grade_level=classroom.grade_level,
        academic_year=classroom.academic_year,
        status=classroom.status,
        created_at=classroom.created_at,
        updated_at=classroom.updated_at,
    )


@router.get("/{classroom_id}", response_model=ClassroomView)
def get_classroom(
    classroom_id: UUID,
    actor: Actor = Depends(get_current_teacher),
    unit_of_work: UnitOfWork = Depends(get_unit_of_work),
) -> ClassroomView:
    service = ClassroomApplicationService(unit_of_work)
    try:
        classroom, counts = service.get_classroom(actor, classroom_id)
    except PermissionDeniedError as exc:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=str(exc),
        ) from exc
    except NotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc

    return ClassroomView(
        classroom_id=classroom.classroom_id,
        name=classroom.name,
        grade_level=classroom.grade_level,
        academic_year=classroom.academic_year,
        status=classroom.status,
        created_at=classroom.created_at,
        updated_at=classroom.updated_at,
        session_count=counts["session_count"],
        group_count=counts["group_count"],
        active_group_count=counts["active_group_count"],
    )


@router.patch("/{classroom_id}", response_model=ClassroomView)
def update_classroom(
    classroom_id: UUID,
    payload: ClassroomUpdateRequest,
    actor: Actor = Depends(get_current_teacher),
    unit_of_work: UnitOfWork = Depends(get_unit_of_work),
) -> ClassroomView:
    service = ClassroomApplicationService(unit_of_work)
    try:
        classroom = service.update_classroom(
            actor,
            classroom_id,
            name=payload.name,
            grade_level=payload.grade_level,
            academic_year=payload.academic_year,
            status=payload.status,
        )
    except PermissionDeniedError as exc:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=str(exc),
        ) from exc
    except NotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(exc),
        ) from exc

    return ClassroomView(
        classroom_id=classroom.classroom_id,
        name=classroom.name,
        grade_level=classroom.grade_level,
        academic_year=classroom.academic_year,
        status=classroom.status,
        created_at=classroom.created_at,
        updated_at=classroom.updated_at,
    )


@router.get("/{classroom_id}/investigation-summary")
def classroom_investigation_summary(
    classroom_id: UUID,
    actor: Actor = Depends(get_current_teacher),
    unit_of_work: UnitOfWork = Depends(get_unit_of_work),
) -> dict:
    service = ClassroomResultsApplicationService(unit_of_work)
    try:
        return service.classroom_summary(actor, classroom_id)
    except PermissionDeniedError as exc:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=str(exc),
        ) from exc
    except NotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc


# ---------- classroom join codes + members ---------- #
from fastapi import Body

from app.core.config import get_settings
from app.core.domain_errors import ConflictError
from app.services.classroom_membership_application import (
    ClassroomMembershipApplicationService,
)


@router.post("/{classroom_id}/join-code/rotate")
def rotate_classroom_join_code(
    classroom_id: UUID,
    actor: Actor = Depends(get_current_teacher),
    unit_of_work: UnitOfWork = Depends(get_unit_of_work),
) -> dict:
    """Generate (or rotate) the classroom join code.

    The raw code is returned exactly once — only its digest is kept.
    Rotating invalidates every previously shared code.
    """
    settings = get_settings()
    if not settings.JOIN_CODE_PEPPER.strip():
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Classroom joining is not configured.",
        )

    service = ClassroomMembershipApplicationService(unit_of_work)
    try:
        code, rotated_at = service.rotate_join_code(actor, classroom_id, settings.JOIN_CODE_PEPPER)
    except PermissionDeniedError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc
    except NotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ConflictError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc

    return {"join_code": code, "rotated_at": rotated_at.isoformat()}


@router.get("/{classroom_id}/members")
def list_classroom_members(
    classroom_id: UUID,
    actor: Actor = Depends(get_current_teacher),
    unit_of_work: UnitOfWork = Depends(get_unit_of_work),
) -> list[dict]:
    """List active members of a classroom (teacher view)."""
    service = ClassroomMembershipApplicationService(unit_of_work)
    try:
        return service.list_members(actor, classroom_id)
    except PermissionDeniedError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc
    except NotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@router.delete("/{classroom_id}/members/{membership_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_classroom_member(
    classroom_id: UUID,
    membership_id: UUID,
    actor: Actor = Depends(get_current_teacher),
    unit_of_work: UnitOfWork = Depends(get_unit_of_work),
) -> None:
    """Revoke a student's membership in this classroom."""
    service = ClassroomMembershipApplicationService(unit_of_work)
    try:
        service.remove_member(actor, classroom_id, membership_id)
    except PermissionDeniedError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc
    except NotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
