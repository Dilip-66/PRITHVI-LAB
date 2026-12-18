"""Classroom session API routes."""

import json
from datetime import datetime, timedelta, timezone
from uuid import UUID, uuid4

from fastapi import APIRouter, Body, Depends, Header, HTTPException, Response, status

from app.api.dependencies import get_current_actor, get_unit_of_work
from app.core.config import get_settings
from app.core.domain_errors import (
    ConflictError,
    IdempotencyConflictError,
    NotFoundError,
    PermissionDeniedError,
    SessionNotJoinableError,
)
from app.core.unit_of_work import UnitOfWork
from app.models.classroom import SessionMemberRole
from app.models.identity import Actor
from app.schemas.classroom import (
    ClassroomGroupAssignRequest,
    ClassroomGroupCreateRequest,
    ClassroomGroupListResponse,
    ClassroomGroupMoveRequest,
    ClassroomGroupMutationResponse,
    ClassroomGroupRenameRequest,
    ClassroomJoinRequest,
    ClassroomJoinResponse,
    ClassroomSessionCreateRequest,
    ClassroomSessionCreateResponse,
)
from app.services.classroom_group_application import (
    ClassroomGroupApplicationService,
)
from app.services.classroom_join_application import (
    ClassroomJoinApplicationService,
)
from app.services.classroom_session_application import (
    ClassroomSessionApplicationService,
)
from app.services.idempotency import IdempotencyKey

router = APIRouter(tags=["Classrooms"])


@router.post(
    "/sessions",
    status_code=status.HTTP_201_CREATED,
    response_model=ClassroomSessionCreateResponse,
)
def create_classroom_session(
    response: Response,
    body: ClassroomSessionCreateRequest = Body(...),
    idempotency_key: str = Header(alias="Idempotency-Key"),
    actor: Actor = Depends(get_current_actor),
    unit_of_work: UnitOfWork = Depends(get_unit_of_work),
) -> ClassroomSessionCreateResponse:
    """Create a classroom session (idempotent)."""

    session_id = uuid4()
    now = datetime.now(timezone.utc)
    expires_at = now + timedelta(minutes=body.duration_minutes)

    result_reference = json.dumps({
        "session_id": str(session_id),
        "owner_actor_id": str(actor.actor_id),
        "created_at": now.isoformat(),
        "expires_at": expires_at.isoformat(),
        "status": "active",
    })

    service = ClassroomSessionApplicationService(unit_of_work)

    key = IdempotencyKey(
        actor_id=actor.actor_id,
        operation="create_classroom_session",
        key=idempotency_key,
    )

    try:
        result = service.create_session(
            actor=actor,
            idempotency_key=key,
            request_fingerprint=idempotency_key,
            result_reference=result_reference,
            duration_minutes=body.duration_minutes,
        )
    except PermissionDeniedError as exc:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=str(exc),
        ) from exc
    except IdempotencyConflictError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        ) from exc
    except ConflictError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        ) from exc

    response.status_code = (
        status.HTTP_201_CREATED
        if result.join_code_available
        else status.HTTP_200_OK
    )

    return ClassroomSessionCreateResponse(
        session_id=result.session_id,
        owner_actor_id=result.owner_actor_id,
        join_code=result.join_code,
        join_code_available=result.join_code_available,
        created_at=result.created_at,
        expires_at=result.expires_at,
        status=result.status,
    )


@router.post(
    "/join",
    response_model=ClassroomJoinResponse,
    status_code=status.HTTP_201_CREATED,
    responses={
        200: {"description": "Existing membership or idempotent replay."},
        403: {"description": "Active student permission required."},
        404: {"description": "Invalid or unavailable join code."},
        409: {"description": "Session closed, expired, or request conflict."},
        503: {"description": "Join service is not configured."},
    },
)
def join_classroom(
    payload: ClassroomJoinRequest,
    response: Response,
    idempotency_key: str = Header(
        alias="Idempotency-Key", min_length=1, max_length=200
    ),
    actor: Actor = Depends(get_current_actor),
    unit_of_work: UnitOfWork = Depends(get_unit_of_work),
) -> ClassroomJoinResponse:
    """Join a student to a classroom session using a join code."""
    if not idempotency_key.strip():
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Idempotency-Key cannot be blank.",
        )

    settings = get_settings()
    if not settings.JOIN_CODE_PEPPER.strip():
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Classroom joining is not configured.",
        )

    session_id = uuid4()
    membership_id = uuid4()
    now = datetime.now(timezone.utc)
    expires_at = now + timedelta(minutes=240)

    result_reference = json.dumps({
        "session_id": str(session_id),
        "membership_id": str(membership_id),
        "joined_at": now.isoformat(),
        "expires_at": expires_at.isoformat(),
        "status": "active",
        "role": SessionMemberRole.PARTICIPANT.value,
    })

    service = ClassroomJoinApplicationService(unit_of_work)

    key = IdempotencyKey(
        actor_id=actor.actor_id,
        operation="join_classroom_session",
        key=idempotency_key,
    )

    try:
        result = service.join_session(
            actor=actor,
            idempotency_key=key,
            request_fingerprint=idempotency_key,
            result_reference=result_reference,
            join_code=payload.join_code,
            pepper=settings.JOIN_CODE_PEPPER,
        )
    except PermissionDeniedError as exc:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=str(exc),
        ) from exc
    except IdempotencyConflictError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        ) from exc
    except (NotFoundError, SessionNotJoinableError) as exc:
        if isinstance(exc, SessionNotJoinableError):
            status_code = status.HTTP_409_CONFLICT
        else:
            status_code = status.HTTP_404_NOT_FOUND
        raise HTTPException(
            status_code=status_code,
            detail=str(exc),
        ) from exc
    except ConflictError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        ) from exc

    response.status_code = (
        status.HTTP_201_CREATED
        if result.role is SessionMemberRole.PARTICIPANT
        else status.HTTP_200_OK
    )

    return ClassroomJoinResponse(
        session_id=result.session_id,
        membership_id=result.membership_id,
        joined_at=result.joined_at,
        expires_at=result.expires_at,
        status=result.status,
        role=result.role,
    )


def _run_group_mutation(
    response: Response,
    operation,
    idempotency_key: str | None = None,
    success_status: int = status.HTTP_200_OK,
) -> ClassroomGroupMutationResponse:
    if idempotency_key is not None and not idempotency_key.strip():
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Idempotency-Key cannot be blank.",
        )
    try:
        result = operation()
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
    except SessionNotJoinableError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        ) from exc
    except IdempotencyConflictError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        ) from exc
    except ConflictError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        ) from exc
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(exc),
        ) from exc
    response.status_code = (
        status.HTTP_200_OK if result.replayed else success_status
    )
    return ClassroomGroupMutationResponse(
        data=result.data,
        replayed=result.replayed,
    )


@router.post(
    "/sessions/{session_id}/groups",
    response_model=ClassroomGroupMutationResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_classroom_group(
    session_id: UUID,
    response: Response,
    payload: ClassroomGroupCreateRequest = Body(...),
    idempotency_key: str = Header(
        alias="Idempotency-Key",
        min_length=1,
        max_length=200,
    ),
    actor: Actor = Depends(get_current_actor),
    unit_of_work: UnitOfWork = Depends(get_unit_of_work),
) -> ClassroomGroupMutationResponse:
    """Create a classroom group (idempotent)."""
    service = ClassroomGroupApplicationService(unit_of_work)
    return _run_group_mutation(
        response,
        lambda: service.create_group(
            actor,
            session_id,
            payload.name,
            IdempotencyKey(
                actor_id=actor.actor_id,
                operation="create_classroom_group",
                key=idempotency_key,
            ),
        ),
        idempotency_key=idempotency_key,
        success_status=status.HTTP_201_CREATED,
    )


@router.get(
    "/sessions/{session_id}/groups",
    response_model=ClassroomGroupListResponse,
)
def list_classroom_groups(
    session_id: UUID,
    response: Response,
    actor: Actor = Depends(get_current_actor),
    unit_of_work: UnitOfWork = Depends(get_unit_of_work),
) -> ClassroomGroupListResponse:
    """List groups and their memberships for a session."""
    service = ClassroomGroupApplicationService(unit_of_work)
    try:
        groups = service.list_groups(actor, session_id)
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
    return ClassroomGroupListResponse(groups=groups)


@router.patch(
    "/groups/{group_id}",
    response_model=ClassroomGroupMutationResponse,
    status_code=status.HTTP_200_OK,
)
def rename_classroom_group(
    group_id: UUID,
    response: Response,
    payload: ClassroomGroupRenameRequest = Body(...),
    idempotency_key: str = Header(
        alias="Idempotency-Key",
        min_length=1,
        max_length=200,
    ),
    actor: Actor = Depends(get_current_actor),
    unit_of_work: UnitOfWork = Depends(get_unit_of_work),
) -> ClassroomGroupMutationResponse:
    """Rename a classroom group (idempotent)."""
    service = ClassroomGroupApplicationService(unit_of_work)
    return _run_group_mutation(
        response,
        lambda: service.rename_group(
            actor,
            group_id,
            payload.name,
            IdempotencyKey(
                actor_id=actor.actor_id,
                operation="rename_classroom_group",
                key=idempotency_key,
            ),
        ),
        idempotency_key=idempotency_key,
    )


@router.post(
    "/groups/{group_id}/archive",
    response_model=ClassroomGroupMutationResponse,
    status_code=status.HTTP_200_OK,
)
def archive_classroom_group(
    group_id: UUID,
    response: Response,
    idempotency_key: str = Header(
        alias="Idempotency-Key",
        min_length=1,
        max_length=200,
    ),
    actor: Actor = Depends(get_current_actor),
    unit_of_work: UnitOfWork = Depends(get_unit_of_work),
) -> ClassroomGroupMutationResponse:
    """Archive a classroom group and deactivate its memberships."""
    service = ClassroomGroupApplicationService(unit_of_work)
    return _run_group_mutation(
        response,
        lambda: service.archive_group(
            actor,
            group_id,
            IdempotencyKey(
                actor_id=actor.actor_id,
                operation="archive_classroom_group",
                key=idempotency_key,
            ),
        ),
        idempotency_key=idempotency_key,
    )


@router.post(
    "/groups/{group_id}/members",
    response_model=ClassroomGroupMutationResponse,
    status_code=status.HTTP_201_CREATED,
)
def assign_student_to_group(
    group_id: UUID,
    response: Response,
    payload: ClassroomGroupAssignRequest = Body(...),
    idempotency_key: str = Header(
        alias="Idempotency-Key",
        min_length=1,
        max_length=200,
    ),
    actor: Actor = Depends(get_current_actor),
    unit_of_work: UnitOfWork = Depends(get_unit_of_work),
) -> ClassroomGroupMutationResponse:
    """Assign a student to a group (idempotent)."""
    service = ClassroomGroupApplicationService(unit_of_work)
    return _run_group_mutation(
        response,
        lambda: service.assign_student(
            actor,
            group_id,
            payload.student_actor_id,
            IdempotencyKey(
                actor_id=actor.actor_id,
                operation="assign_student_to_group",
                key=idempotency_key,
            ),
        ),
        idempotency_key=idempotency_key,
        success_status=status.HTTP_201_CREATED,
    )


@router.delete(
    "/groups/{group_id}/members/{student_actor_id}",
    response_model=ClassroomGroupMutationResponse,
    status_code=status.HTTP_200_OK,
)
def remove_student_from_group(
    group_id: UUID,
    student_actor_id: UUID,
    response: Response,
    idempotency_key: str = Header(
        alias="Idempotency-Key",
        min_length=1,
        max_length=200,
    ),
    actor: Actor = Depends(get_current_actor),
    unit_of_work: UnitOfWork = Depends(get_unit_of_work),
) -> ClassroomGroupMutationResponse:
    """Remove a student from a group (idempotent)."""
    service = ClassroomGroupApplicationService(unit_of_work)
    return _run_group_mutation(
        response,
        lambda: service.remove_student(
            actor,
            group_id,
            student_actor_id,
            IdempotencyKey(
                actor_id=actor.actor_id,
                operation="remove_student_from_group",
                key=idempotency_key,
            ),
        ),
        idempotency_key=idempotency_key,
    )


@router.post(
    "/groups/{group_id}/members/{student_actor_id}/leader",
    response_model=ClassroomGroupMutationResponse,
    status_code=status.HTTP_200_OK,
)
def appoint_group_leader(
    group_id: UUID,
    student_actor_id: UUID,
    response: Response,
    idempotency_key: str = Header(
        alias="Idempotency-Key",
        min_length=1,
        max_length=200,
    ),
    actor: Actor = Depends(get_current_actor),
    unit_of_work: UnitOfWork = Depends(get_unit_of_work),
) -> ClassroomGroupMutationResponse:
    """Appoint a student as group leader (idempotent)."""
    service = ClassroomGroupApplicationService(unit_of_work)
    return _run_group_mutation(
        response,
        lambda: service.appoint_leader(
            actor,
            group_id,
            student_actor_id,
            IdempotencyKey(
                actor_id=actor.actor_id,
                operation="appoint_group_leader",
                key=idempotency_key,
            ),
        ),
        idempotency_key=idempotency_key,
    )


@router.post(
    "/groups/{source_group_id}/members/{student_actor_id}/move",
    response_model=ClassroomGroupMutationResponse,
    status_code=status.HTTP_200_OK,
)
def move_student_between_groups(
    source_group_id: UUID,
    student_actor_id: UUID,
    response: Response,
    payload: ClassroomGroupMoveRequest = Body(...),
    idempotency_key: str = Header(
        alias="Idempotency-Key",
        min_length=1,
        max_length=200,
    ),
    actor: Actor = Depends(get_current_actor),
    unit_of_work: UnitOfWork = Depends(get_unit_of_work),
) -> ClassroomGroupMutationResponse:
    """Move a student between groups (idempotent)."""
    service = ClassroomGroupApplicationService(unit_of_work)
    return _run_group_mutation(
        response,
        lambda: service.move_student(
            actor,
            source_group_id,
            payload.target_group_id,
            student_actor_id,
            IdempotencyKey(
                actor_id=actor.actor_id,
                operation="move_student_between_groups",
                key=idempotency_key,
            ),
        ),
        idempotency_key=idempotency_key,
    )
