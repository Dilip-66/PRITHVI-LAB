"""Teacher dashboard overview route."""

from fastapi import APIRouter, Depends

from app.api.dependencies import get_current_teacher, get_unit_of_work
from app.core.unit_of_work import UnitOfWork
from app.models.identity import Actor
from app.services.teacher_overview_application import (
    TeacherOverviewApplicationService,
)

router = APIRouter(tags=["Teacher Overview"])


@router.get("/teacher/overview")
def teacher_overview(
    actor: Actor = Depends(get_current_teacher),
    unit_of_work: UnitOfWork = Depends(get_unit_of_work),
) -> dict:
    service = TeacherOverviewApplicationService(unit_of_work)
    return service.get_overview(actor)
