"""Teacher review routes: queue, evidence detail, auditable decisions."""

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.api.dependencies import get_current_teacher, get_unit_of_work
from app.core.domain_errors import (
    ConflictError,
    InvalidStateTransitionError,
    NotFoundError,
    PermissionDeniedError,
)
from app.core.unit_of_work import UnitOfWork
from app.models.identity import Actor
from app.schemas.teacher_review import ReviewDecisionRequest
from app.services.teacher_review_application import (
    TeacherReviewApplicationService,
)

router = APIRouter(tags=["Teacher Reviews"])


def _handle(exc: Exception) -> HTTPException:
    if isinstance(exc, NotFoundError):
        return HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))
    if isinstance(exc, PermissionDeniedError):
        return HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc))
    if isinstance(exc, (ConflictError, InvalidStateTransitionError)):
        return HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc))
    if isinstance(exc, ValueError):
        return HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(exc),
        )
    return HTTPException(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        detail="An unexpected error occurred.",
    )


def _queue_item_view(item: dict) -> dict:
    return {
        **item,
        "experiment_id": str(item["experiment_id"]),
        "session_id": str(item["session_id"]),
        "group_id": str(item["group_id"]),
        "submitted_at": (
            item["submitted_at"].isoformat() if item["submitted_at"] else None
        ),
    }


@router.get("/queue")
def review_queue(
    classroom_id: UUID | None = Query(default=None),
    session_id: UUID | None = Query(default=None),
    review_status: str | None = Query(default=None),
    actor: Actor = Depends(get_current_teacher),
    unit_of_work: UnitOfWork = Depends(get_unit_of_work),
) -> list[dict]:
    service = TeacherReviewApplicationService(unit_of_work)
    queue = [_queue_item_view(item) for item in service.get_queue(actor)]

    # Optional filters; ownership already enforced inside the service.
    if session_id is not None:
        queue = [item for item in queue if item["session_id"] == str(session_id)]
    if review_status == "pending":
        queue = [item for item in queue if item["attempt_status"] == "submitted"]
    elif review_status == "reviewed":
        queue = [item for item in queue if item["attempt_status"] == "reviewed"]

    if classroom_id is not None:
        allowed_session_ids = {
            str(session.session_id)
            for session in unit_of_work.investigation.list_sessions_by_classroom(
                classroom_id
            )
            if session.owner_actor_id == actor.actor_id
        }
        queue = [item for item in queue if item["session_id"] in allowed_session_ids]

    return queue


@router.get("/history")
def review_history(
    actor: Actor = Depends(get_current_teacher),
    unit_of_work: UnitOfWork = Depends(get_unit_of_work),
) -> list[dict]:
    service = TeacherReviewApplicationService(unit_of_work)
    return [_queue_item_view(item) for item in service.get_history(actor)]


@router.get("/{attempt_id}")
def review_detail(
    attempt_id: UUID,
    actor: Actor = Depends(get_current_teacher),
    unit_of_work: UnitOfWork = Depends(get_unit_of_work),
) -> dict:
    service = TeacherReviewApplicationService(unit_of_work)
    try:
        detail = service.get_detail(actor, attempt_id)
    except Exception as exc:
        raise _handle(exc) from exc

    return {
        **detail,
        "experiment_id": str(detail["experiment_id"]),
        "session_id": str(detail["session_id"]),
        "group_id": str(detail["group_id"]),
        "submitted_at": (
            detail["submitted_at"].isoformat()
            if detail["submitted_at"]
            else None
        ),
    }


@router.post("/{attempt_id}/decision")
def record_decision(
    attempt_id: UUID,
    payload: ReviewDecisionRequest,
    actor: Actor = Depends(get_current_teacher),
    unit_of_work: UnitOfWork = Depends(get_unit_of_work),
) -> dict:
    service = TeacherReviewApplicationService(unit_of_work)
    try:
        result = service.record_decision(
            actor,
            attempt_id,
            decision=payload.decision,
            feedback=payload.feedback,
            expected_revision_number=payload.expected_revision_number,
        )
    except Exception as exc:
        raise _handle(exc) from exc

    return {
        **result,
        "review_id": str(result["review_id"]),
        "experiment_id": str(result["experiment_id"]),
        "created_at": result["created_at"].isoformat(),
    }
