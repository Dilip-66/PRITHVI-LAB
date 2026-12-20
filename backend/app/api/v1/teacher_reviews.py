"""Teacher review routes: queue, evidence detail, auditable decisions."""

from dataclasses import asdict, is_dataclass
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
from app.services.classroom_results_application import (
    ClassroomResultsApplicationService,
)
from app.services.teacher_overview_application import (
    TeacherOverviewApplicationService,
)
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

@router.get("/classroom/{classroom_id}/summary")
def classroom_summary(
    classroom_id: UUID,
    actor: Actor = Depends(get_current_teacher),
    unit_of_work: UnitOfWork = Depends(get_unit_of_work),
) -> dict:
    """Teacher-facing classroom investigation summary with per-session stats."""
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


@router.get("/{attempt_id}/report")
def experiment_report(
    attempt_id: UUID,
    actor: Actor = Depends(get_current_teacher),
    unit_of_work: UnitOfWork = Depends(get_unit_of_work),
) -> dict:
    """Full experiment report for teacher review — includes all evidence."""
    service = TeacherReviewApplicationService(unit_of_work)
    try:
        return service.get_detail(actor, attempt_id)
    except NotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc
    except PermissionDeniedError as exc:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=str(exc),
        ) from exc


@router.get("/student/{actor_id}/experiments/{experiment_id}/report")
def student_experiment_report(
    actor_id: UUID,
    experiment_id: UUID,
    actor: Actor = Depends(get_current_teacher),
    unit_of_work: UnitOfWork = Depends(get_unit_of_work),
) -> dict:
    """Teacher view of a student's experiment report."""
    # Verify teacher can access this student's experiments
    # First check the student has access to at least one experiment in a session
    experiments = (
        unit_of_work.investigation.list_experiments_by_actor(actor_id)
        if hasattr(unit_of_work.investigation, "list_experiments_by_actor")
        else []
    )
    # For now, verify ownership via the experiment
    experiment = unit_of_work.experiments.get_by_id(experiment_id)
    if experiment is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Experiment not found.",
        )
    # Verify teacher has access to the session
    session = unit_of_work.investigation.get_investigation_session(
        experiment.session_id, for_update=False
    )
    if session.owner_actor_id != actor.actor_id:
        raise PermissionDeniedError(
            "You do not have access to this student's experiment."
        )
    # Get the full experiment detail
    service = TeacherReviewApplicationService(unit_of_work)
    try:
        detail = service.get_detail(actor, experiment_id)
        # Filter to only include student-relevant fields
        return {
            "experiment_id": detail["experiment_id"],
            "session_id": detail["session_id"],
            "session_title": detail["session_title"],
            "experiment_type": detail["experiment_type"],
            "status": detail["status"],
            "submitted_at": detail["submitted_at"],
            "explanation": detail["explanation"],
            "configuration": detail.get("configuration"),
            "prediction": detail.get("prediction"),
            "theory": detail.get("theory"),
            "simulation": detail.get("simulation"),
            "measurement": detail.get("measurement"),
            "calorimetry": detail.get("calorimetry"),
            "bisection": detail.get("bisection"),
            "trials": detail.get("trials"),
            "explanation": detail.get("explanation"),
            "revision_number": detail.get("revision_number"),
        }
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Could not generate student report.",
        )



def _configuration_dict(configuration) -> dict:
    """Serialize a configuration aggregate to a plain mapping."""
    if configuration is None:
        return {}
    if is_dataclass(configuration):
        data = asdict(configuration)
        return {
            key: (value.value if hasattr(value, "value") else value)
            for key, value in data.items()
        }
    if isinstance(configuration, dict):
        return dict(configuration)
    return {}


def _student_export_payload(detail: dict, experiment) -> dict:
    """Shape a review detail view for the student experiment exporters."""
    prediction = dict(detail.get("prediction") or {})
    measurement = detail.get("measurement") or None
    if measurement and measurement.get("prediction"):
        prediction.setdefault(
            "predicted_value_mm",
            measurement["prediction"].get("predicted_value_mm"),
        )

    return {
        "experiment_id": str(detail["experiment_id"]),
        "session_id": str(detail["session_id"]),
        "session_title": detail.get("session_title", ""),
        "experiment_type": detail.get("experiment_type", ""),
        "status": detail.get("attempt_status", ""),
        "submitted_at": (
            detail["submitted_at"].isoformat()
            if detail.get("submitted_at")
            else ""
        ),
        "explanation": detail.get("explanation") or "",
        "configuration": _configuration_dict(
            experiment.configuration
            if experiment.configuration is not None
            else experiment.measurement_configuration
        ),
        "prediction": prediction or None,
        "theory": detail.get("theory"),
        "simulation": detail.get("simulation"),
        "trials": detail.get("trials") or [],
        "measurement": measurement,
        "calorimetry": detail.get("calorimetry"),
        "bisection": (
            detail.get("results")
            if experiment.experiment_type.is_bisection
            else None
        ),
    }


def _classroom_summary(actor: Actor, unit_of_work: UnitOfWork, classroom_id: UUID) -> dict:
    service = ClassroomResultsApplicationService(unit_of_work)
    try:
        return service.classroom_summary(actor, classroom_id)
    except (NotFoundError, PermissionDeniedError, ConflictError, ValueError) as exc:
        raise _handle(exc) from exc


def _teacher_overview(actor: Actor, unit_of_work: UnitOfWork) -> dict:
    service = TeacherOverviewApplicationService(unit_of_work)
    return service.get_overview(actor)


def _experiment_export(
    actor: Actor, unit_of_work: UnitOfWork, experiment_id: UUID
) -> tuple[dict, dict]:
    service = TeacherReviewApplicationService(unit_of_work)
    try:
        detail = service.get_detail(actor, experiment_id)
    except Exception as exc:
        raise _handle(exc) from exc
    experiment = unit_of_work.experiments.get_by_id(experiment_id)
    return detail, _student_export_payload(detail, experiment)


@router.get("/export/csv/{report_type}")
def export_report_csv(
    report_type: str,
    classroom_id: UUID | None = Query(default=None),
    experiment_id: UUID | None = Query(default=None),
    actor: Actor = Depends(get_current_teacher),
    unit_of_work: UnitOfWork = Depends(get_unit_of_work),
) -> dict:
    """Export a report as CSV bytes.

    Supported report_types: classroom, teacher_overview, student_experiment.
    Requires query params: classroom_id, experiment_id as applicable.
    Returns a base64-encoded CSV file that the frontend can download.
    """
    import base64

    from app.services.reports.export import (
        export_classroom_csv,
        export_student_experiment_csv,
        export_teacher_overview_csv,
    )

    if report_type == "classroom":
        if classroom_id is None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="classroom_id is required for the classroom report.",
            )
        csv_bytes = export_classroom_csv(
            _classroom_summary(actor, unit_of_work, classroom_id)
        )
    elif report_type == "teacher_overview":
        csv_bytes = export_teacher_overview_csv(
            _teacher_overview(actor, unit_of_work)
        )
    elif report_type == "student_experiment":
        if experiment_id is None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="experiment_id is required for the student experiment report.",
            )
        _, payload = _experiment_export(actor, unit_of_work, experiment_id)
        csv_bytes = export_student_experiment_csv(payload)
    else:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid report type.",
        )

    b64 = base64.b64encode(csv_bytes).decode("ascii")
    return {"csv_base64": b64, "filename": f"{report_type}_report.csv"}


@router.get("/export/pdf/teacher-overview")
def export_teacher_overview_pdf(
    actor: Actor = Depends(get_current_teacher),
    unit_of_work: UnitOfWork = Depends(get_unit_of_work),
) -> dict:
    """Export teacher overview as PDF."""
    import base64

    from app.services.reports.export import (
        export_teacher_overview_pdf as _export_pdf,
    )

    overview_data = _teacher_overview(actor, unit_of_work)
    pdf_bytes = _export_pdf(overview_data)
    b64 = base64.b64encode(pdf_bytes).decode("ascii")
    return {"pdf_base64": b64, "filename": "teacher_overview_report.pdf"}


@router.get("/export/pdf/{report_type}")
def export_report_pdf(
    report_type: str,
    classroom_id: UUID | None = Query(default=None),
    experiment_id: UUID | None = Query(default=None),
    actor: Actor = Depends(get_current_teacher),
    unit_of_work: UnitOfWork = Depends(get_unit_of_work),
) -> dict:
    """Export a report as PDF bytes.

    Supported report_types: classroom, teacher_overview, student_experiment.
    Requires query params as for the CSV export endpoints.
    Returns a base64-encoded PDF file that the frontend can download.
    """
    import base64

    from app.services.reports.export import (
        export_classroom_pdf,
        export_student_experiment_pdf,
        export_teacher_overview_pdf,
    )

    if report_type == "student_experiment":
        if experiment_id is None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="experiment_id is required for the student experiment report.",
            )
        _, payload = _experiment_export(actor, unit_of_work, experiment_id)
        pdf_bytes = export_student_experiment_pdf(payload)
    elif report_type == "teacher_overview":
        pdf_bytes = export_teacher_overview_pdf(
            _teacher_overview(actor, unit_of_work)
        )
    elif report_type == "classroom":
        if classroom_id is None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="classroom_id is required for the classroom report.",
            )
        pdf_bytes = export_classroom_pdf(
            _classroom_summary(actor, unit_of_work, classroom_id)
        )
    else:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid report type.",
        )

    b64 = base64.b64encode(pdf_bytes).decode("ascii")
    return {"pdf_base64": b64, "filename": f"{report_type}_report.pdf"}
