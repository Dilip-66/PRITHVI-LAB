"""Classroom-level investigation summaries and results."""

from uuid import UUID

from app.core.domain_errors import (
    NotFoundError,
    PermissionDeniedError,
)
from app.services.investigation_support import (
    build_progress_view,
    require_teacher,
)
from app.services.teacher_review_application import (
    TeacherReviewApplicationService,
)


class ClassroomResultsApplicationService:
    """Aggregate per-session results into classroom summaries."""

    def __init__(self, unit_of_work) -> None:
        self._unit_of_work = unit_of_work

    def classroom_summary(self, actor, classroom_id: UUID) -> dict:
        require_teacher(actor)

        classroom = self._unit_of_work.investigation.get_classroom_by_id(
            classroom_id
        )
        if classroom is None:
            raise NotFoundError("The classroom does not exist.")
        if classroom.owner_actor_id != actor.actor_id:
            raise PermissionDeniedError(
                "You do not have access to this classroom."
            )

        review_service = TeacherReviewApplicationService(self._unit_of_work)
        sessions = self._unit_of_work.investigation.list_sessions_by_classroom(
            classroom_id
        )

        summaries = []
        total_accepted = total_returned = total_rejected = total_pending = 0
        for session in sessions:
            results = review_service.session_results(actor, session.session_id)
            total_accepted += results["accepted_groups"]
            total_returned += results["returned_groups"]
            total_rejected += results["rejected_groups"]
            total_pending += results["pending_reviews"]
            summaries.append(
                {
                    "session_id": str(session.session_id),
                    "title": session.title,
                    "status": session.status.value,
                    "access_mode": session.access_mode.value,
                    "experiment_key": session.experiment_key,
                    "experiment_version": session.experiment_version,
                    "total_groups": results["total_groups"],
                    "started_groups": results["started_groups"],
                    "submitted_groups": results["submitted_groups"],
                    "accepted_groups": results["accepted_groups"],
                    "returned_groups": results["returned_groups"],
                    "rejected_groups": results["rejected_groups"],
                    "pending_reviews": results["pending_reviews"],
                    "started_at": (
                        session.started_at.isoformat()
                        if session.started_at
                        else None
                    ),
                    "closed_at": (
                        session.closed_at.isoformat()
                        if session.closed_at
                        else None
                    ),
                }
            )

        return {
            "classroom_id": str(classroom_id),
            "name": classroom.name,
            "grade_level": classroom.grade_level,
            "academic_year": classroom.academic_year,
            "total_investigations": len(sessions),
            "accepted_groups": total_accepted,
            "returned_groups": total_returned,
            "rejected_groups": total_rejected,
            "pending_reviews": total_pending,
            "investigations": summaries,
        }

    def session_results(self, actor, session_id: UUID) -> dict:
        review_service = TeacherReviewApplicationService(self._unit_of_work)
        return review_service.session_results(actor, session_id)
