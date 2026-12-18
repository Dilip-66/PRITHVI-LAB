"""Teacher dashboard aggregation from real backend data."""

from app.models.investigation import InvestigationStatus
from app.services.investigation_support import (
    build_recent_view,
    require_teacher,
)
from app.services.teacher_review_application import (
    TeacherReviewApplicationService,
)


class TeacherOverviewApplicationService:
    """Compose the /teacher/dashboard data contract."""

    def __init__(self, unit_of_work) -> None:
        self._unit_of_work = unit_of_work

    def get_overview(self, actor) -> dict:
        require_teacher(actor)

        counts = self._unit_of_work.investigation.owner_dashboard_counts(
            actor.actor_id
        )

        recent_sessions = self._unit_of_work.investigation.list_sessions_by_owner(
            actor.actor_id,
            limit=5,
        )
        recent = [
            self._recent_view(session).model_dump(mode="json")
            for session in recent_sessions
        ]

        review_service = TeacherReviewApplicationService(self._unit_of_work)
        pending_items = [
            item
            for item in review_service.get_queue(actor)
            if item["attempt_status"] == "submitted"
        ][:5]
        pending_items = [
            {
                **item,
                "experiment_id": str(item["experiment_id"]),
                "session_id": str(item["session_id"]),
                "group_id": str(item["group_id"]),
                "submitted_at": (
                    item["submitted_at"].isoformat()
                    if item["submitted_at"]
                    else None
                ),
            }
            for item in pending_items
        ]

        return {
            "teacher_name": actor.display_name,
            "active_investigations": counts["active_investigations"],
            "total_classrooms": counts["classrooms"],
            "total_groups": counts["total_groups"],
            "pending_reviews": counts["pending_reviews"],
            "reviewed_submissions": counts["reviewed"],
            "completed_investigations": counts["completed_investigations"],
            "recent_investigations": recent,
            "pending_review_items": pending_items,
        }

    def _recent_view(self, session):
        classroom_name = None
        if session.classroom_id is not None:
            classroom = self._unit_of_work.investigation.get_classroom_by_id(
                session.classroom_id
            )
            classroom_name = classroom.name if classroom else None
        return build_recent_view(self._unit_of_work, session, classroom_name)
