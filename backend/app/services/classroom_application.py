"""Application service for persistent classrooms."""

from dataclasses import replace
from datetime import datetime, timezone
from uuid import UUID, uuid4

from app.core.domain_errors import (
    NotFoundError,
    PermissionDeniedError,
)
from app.models.identity import Actor, ActorStatus, ActorType
from app.models.investigation import Classroom


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _require_owner(
    unit_of_work,
    classroom_id: UUID,
    actor: Actor,
) -> Classroom:
    classroom = unit_of_work.investigation.get_classroom_by_id(classroom_id)

    if classroom is None:
        raise NotFoundError("The classroom does not exist.")

    if classroom.owner_actor_id != actor.actor_id:
        raise PermissionDeniedError(
            "You do not have access to this classroom."
        )

    return classroom


class ClassroomApplicationService:
    """Create and manage teacher-owned classrooms."""

    def __init__(self, unit_of_work) -> None:
        self._unit_of_work = unit_of_work

    def create_classroom(
        self,
        actor: Actor,
        *,
        name: str,
        grade_level: str,
        academic_year: str,
    ) -> Classroom:
        if actor.actor_type is not ActorType.TEACHER:
            raise PermissionDeniedError(
                "Only teachers can create classrooms."
            )
        if actor.status is not ActorStatus.ACTIVE:
            raise PermissionDeniedError(
                "Actor must be active to create a classroom."
            )

        now = _now()
        classroom = Classroom(
            classroom_id=uuid4(),
            owner_actor_id=actor.actor_id,
            name=name,
            grade_level=grade_level,
            academic_year=academic_year,
            status="active",
            created_at=now,
            updated_at=now,
        )
        self._unit_of_work.investigation.create_classroom(classroom)
        self._unit_of_work.investigation.record_audit_event(
            actor_id=actor.actor_id,
            session_id=None,
            classroom_id=classroom.classroom_id,
            action="classroom_created",
            details={"name": classroom.name},
            created_at=now,
        )
        return classroom

    def list_classrooms(self, actor: Actor) -> list[tuple[Classroom, dict]]:
        classrooms = self._unit_of_work.investigation.list_classrooms_by_owner(
            actor.actor_id
        )
        results: list[tuple[Classroom, dict]] = []
        for classroom in classrooms:
            counts = (
                self._unit_of_work.investigation
                .count_sessions_and_groups_by_classroom(
                    classroom.classroom_id
                )
            )
            results.append((classroom, counts))
        return results

    def get_classroom(
        self,
        actor: Actor,
        classroom_id: UUID,
    ) -> tuple[Classroom, dict]:
        classroom = _require_owner(self._unit_of_work, classroom_id, actor)
        counts = (
            self._unit_of_work.investigation
            .count_sessions_and_groups_by_classroom(classroom_id)
        )
        return classroom, counts

    def update_classroom(
        self,
        actor: Actor,
        classroom_id: UUID,
        *,
        name: str | None = None,
        grade_level: str | None = None,
        academic_year: str | None = None,
        status: str | None = None,
    ) -> Classroom:
        classroom = _require_owner(self._unit_of_work, classroom_id, actor)
        updated = replace(
            classroom,
            name=name if name is not None else classroom.name,
            grade_level=(
                grade_level if grade_level is not None else classroom.grade_level
            ),
            academic_year=(
                academic_year
                if academic_year is not None
                else classroom.academic_year
            ),
            status=status if status is not None else classroom.status,
            updated_at=_now(),
        )
        # Re-validate through the model constructor.
        updated = Classroom(
            classroom_id=updated.classroom_id,
            owner_actor_id=updated.owner_actor_id,
            name=updated.name,
            grade_level=updated.grade_level,
            academic_year=updated.academic_year,
            status=updated.status,
            created_at=updated.created_at,
            updated_at=updated.updated_at,
        )
        self._unit_of_work.investigation.update_classroom(updated)
        self._unit_of_work.investigation.record_audit_event(
            actor_id=actor.actor_id,
            session_id=None,
            classroom_id=classroom_id,
            action="classroom_updated",
            details={"status": updated.status},
            created_at=updated.updated_at,
        )
        return updated
