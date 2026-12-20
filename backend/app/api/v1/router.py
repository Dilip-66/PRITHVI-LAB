"""Version 1 API router."""

from fastapi import APIRouter

from app.api.v1 import (
    auth,
    classrooms,
    experiments,
    group_attempts,
    health,
    investigation_sessions,
    pendulum,
    student_access,
    teacher_auth,
    teacher_classrooms,
    teacher_overview,
    teacher_reviews,
    student_portal,
    student_auth,
    student_membership,
    equipment_school,
    equipment_hub,
)

api_router = APIRouter()

api_router.include_router(
    health.router,
    prefix="/health",
)

api_router.include_router(
    auth.router,
    prefix="/auth",
)

api_router.include_router(
    classrooms.router,
    prefix="/classrooms",
)

api_router.include_router(
    teacher_classrooms.router,
    prefix="/classrooms",
)

api_router.include_router(
    teacher_auth.router,
    prefix="/teacher",
)

api_router.include_router(
    teacher_overview.router,
)

api_router.include_router(
    experiments.router,
    prefix="/experiments",
)

api_router.include_router(
    pendulum.router,
    prefix="/pendulum",
)

api_router.include_router(
    investigation_sessions.router,
    prefix="/investigation-sessions",
)

api_router.include_router(
    student_access.router,
    prefix="/student-access",
)

api_router.include_router(
    group_attempts.router,
    prefix="/group-attempts",
)

api_router.include_router(
    teacher_reviews.router,
    prefix="/teacher-reviews",
)

api_router.include_router(
    student_portal.router,
    prefix="/student",
)

api_router.include_router(
    student_auth.router,
    prefix="/student",
)

api_router.include_router(
    student_membership.router,
    prefix="/student",
)

api_router.include_router(
    equipment_school.router,
    prefix="/school/equipment",
)

api_router.include_router(
    equipment_hub.router,
    prefix="/hub",
)
