"""Student access routes: join a session, authorise a group workspace."""

from fastapi import APIRouter, Body, Depends, HTTPException, status

from app.api.dependencies import (
    get_current_actor,
    get_group_token_payload,
    get_unit_of_work,
)
from app.core.config import get_settings
from app.core.domain_errors import (
    NotFoundError,
    PermissionDeniedError,
    SessionNotJoinableError,
)
from app.core.unit_of_work import UnitOfWork
from app.models.identity import Actor
from app.schemas.teacher_review import (
    AuthorizeGroupRequest,
    JoinRequest,
)
from app.services.student_access_application import (
    StudentAccessApplicationService,
)

router = APIRouter(tags=["Student Access"])


def _handle(exc: Exception) -> HTTPException:
    if isinstance(exc, NotFoundError):
        return HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        )
    if isinstance(exc, SessionNotJoinableError):
        return HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        )
    if isinstance(exc, PermissionDeniedError):
        return HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=str(exc),
        )
    if isinstance(exc, ValueError):
        return HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(exc),
        )
    return HTTPException(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        detail="An unexpected error occurred.",
    )


def _pepper() -> str:
    settings = get_settings()
    if not settings.JOIN_CODE_PEPPER.strip():
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Secure code verification is not configured.",
        )
    return settings.JOIN_CODE_PEPPER


@router.post("/join")
def join_session(
    payload: JoinRequest,
    unit_of_work: UnitOfWork = Depends(get_unit_of_work),
) -> dict:
    service = StudentAccessApplicationService(unit_of_work)
    try:
        return service.join_session(payload.session_code, _pepper())
    except Exception as exc:
        raise _handle(exc) from exc


@router.post("/authorize-group")
def authorize_group(
    payload: AuthorizeGroupRequest,
    unit_of_work: UnitOfWork = Depends(get_unit_of_work),
) -> dict:
    service = StudentAccessApplicationService(unit_of_work)
    try:
        return service.authorize_group(
            payload.session_code,
            payload.group_code,
            _pepper(),
        )
    except Exception as exc:
        raise _handle(exc) from exc


@router.get("/me")
def student_me(
    unit_of_work: UnitOfWork = Depends(get_unit_of_work),
    payload=Depends(get_group_token_payload),
    actor: Actor = Depends(get_current_actor),
) -> dict:
    service = StudentAccessApplicationService(unit_of_work)
    try:
        return service.get_me(actor.actor_id, payload)
    except Exception as exc:
        raise _handle(exc) from exc


@router.post("/leave")
def leave_session() -> dict:
    # Bearer group passes are stateless; the client discards its copy.
    # Teachers can revoke every pass by regenerating access codes.
    return {"status": "left"}
