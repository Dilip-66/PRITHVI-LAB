"""Backend API integration tests for teacher dashboard endpoints.

Tests the teacher overview, classrooms, investigations, and reviews
API handlers with mocked Unit of Work; no real database calls.
"""

import asyncio
import inspect
from datetime import datetime, timezone
from unittest.mock import MagicMock, patch
from uuid import uuid4

import pytest
from fastapi import HTTPException

from app.core.domain_errors import PermissionDeniedError
from app.api.v1.teacher_overview import teacher_overview
from app.api.v1.teacher_classrooms import (
    list_classrooms,
    create_classroom,
)
from app.api.v1.investigation_sessions import list_sessions
from app.api.v1.teacher_reviews import review_queue, review_history
from app.models.identity import Actor, ActorStatus, ActorType


def _make_teacher(display_name="Dr. Rao"):
    return Actor(
        actor_id=uuid4(),
        actor_type=ActorType.TEACHER,
        display_name=display_name,
        status=ActorStatus.ACTIVE,
        user_id=uuid4(),
    )


def _make_mock_uow(overview_counts=None, recent_sessions=None,
                   classrooms=None, investigation_sessions=None,
                   review_queue_items=None):
    """Build a mocked UnitOfWork with investigation repository responses."""
    mock_uow = MagicMock()
    mock_uow.__enter__.return_value = mock_uow
    mock_uow.__exit__.return_value = False

    # owner_dashboard_counts
    mock_uow.investigation.owner_dashboard_counts.return_value = (
        overview_counts or {
            "classrooms": 2,
            "active_investigations": 3,
            "total_groups": 6,
            "pending_reviews": 1,
            "reviewed": 4,
            "completed_investigations": 2,
        }
    )

    # list_sessions_by_owner
    mock_uow.investigation.list_sessions_by_owner.return_value = (
        recent_sessions or []
    )

    # get_classroom_by_id (used by _recent_view)
    mock_uow.investigation.get_classroom_by_id.return_value = None

    # list_classrooms (classroom app service uses UoW directly)
    mock_uow.investigation.list_classrooms_by_owner.return_value = (
        classrooms or []
    )

    # investigation sessions list
    mock_uow.investigation.list_sessions_by_owner.return_value = (
        investigation_sessions or []
    )
    mock_uow.investigation.list_sessions_by_classroom.return_value = []

    # TeacherReviewApplicationService uses unit_of_work.investigation
    # for classroom sessions filter in review_queue
    mock_uow.investigation.list_sessions_by_classroom.return_value = []

    return mock_uow


def _run(coro):
    """Run a coroutine, or return the value directly if it is not awaitable.

    The route handlers under test are synchronous ``def`` functions that
    return a dict, so ``asyncio.run`` would reject them. Handle both shapes.
    """
    if inspect.isawaitable(coro):
        return asyncio.run(coro)
    return coro


# ------------------------------------------------------------------
# Teacher overview API
# ------------------------------------------------------------------


def test_teacher_overview_returns_dashboard_counts():
    """teacher_overview endpoint returns aggregated dashboard data."""
    teacher = _make_teacher()
    mock_uow = _make_mock_uow()

    with patch("app.api.v1.teacher_overview.get_current_teacher",
               return_value=teacher), \
         patch("app.api.v1.teacher_overview.get_unit_of_work",
               return_value=mock_uow):
        result = _run(teacher_overview(actor=teacher, unit_of_work=mock_uow))

    assert result["teacher_name"] == "Dr. Rao"
    assert result["total_classrooms"] == 2
    assert result["active_investigations"] == 3
    assert result["total_groups"] == 6
    assert result["pending_reviews"] == 1
    assert result["reviewed_submissions"] == 4
    assert result["completed_investigations"] == 2
    assert "recent_investigations" in result
    assert "pending_review_items" in result


def test_teacher_overview_requires_teacher_actor():
    """Non-teacher actor is rejected."""
    student = Actor(
        actor_id=uuid4(),
        actor_type=ActorType.STUDENT,
        display_name="Student",
        status=ActorStatus.ACTIVE,
        user_id=uuid4(),
    )
    mock_uow = _make_mock_uow()

    with patch("app.api.v1.teacher_overview.get_current_teacher",
               side_effect=HTTPException(
                   status_code=403,
                   detail="A teacher account is required for this operation.",
               )):
        with pytest.raises(PermissionDeniedError):
            _run(teacher_overview(actor=student, unit_of_work=mock_uow))


# ------------------------------------------------------------------
# Teacher classrooms API
# ------------------------------------------------------------------


def test_list_classrooms_returns_classroom_views():
    """list_classrooms endpoint returns classrooms with counts."""
    teacher = _make_teacher()
    mock_uow = _make_mock_uow()

    # Mock the service's list_classrooms to return (classroom, counts) tuples
    fake_classroom = MagicMock()
    fake_classroom.classroom_id = uuid4()
    fake_classroom.name = "Grade 9 Physics"
    fake_classroom.grade_level = "9"
    fake_classroom.academic_year = "2026-27"
    fake_classroom.status = "active"
    fake_classroom.created_at = datetime.now(timezone.utc)
    fake_classroom.updated_at = datetime.now(timezone.utc)

    with patch("app.api.v1.teacher_classrooms.ClassroomApplicationService") \
            as mock_service_cls:
        mock_service = MagicMock()
        mock_service.list_classrooms.return_value = [
            (fake_classroom, {
                "session_count": 2,
                "group_count": 4,
                "active_group_count": 3,
            })
        ]
        mock_service_cls.return_value = mock_service

        with patch("app.api.v1.teacher_classrooms.get_current_teacher",
                   return_value=teacher), \
             patch("app.api.v1.teacher_classrooms.get_unit_of_work",
                   return_value=mock_uow):
            result = _run(list_classrooms(actor=teacher, unit_of_work=mock_uow))

    assert len(result) == 1
    assert result[0].name == "Grade 9 Physics"
    assert result[0].session_count == 2
    assert result[0].group_count == 4
    assert result[0].active_group_count == 3


def test_create_classroom_returns_created_classroom():
    """create_classroom endpoint returns the created classroom."""
    teacher = _make_teacher()
    mock_uow = _make_mock_uow()

    fake_classroom = MagicMock()
    fake_classroom.classroom_id = uuid4()
    fake_classroom.name = "New Classroom"
    fake_classroom.grade_level = "10"
    fake_classroom.academic_year = "2026-27"
    fake_classroom.status = "active"
    fake_classroom.created_at = datetime.now(timezone.utc)
    fake_classroom.updated_at = datetime.now(timezone.utc)

    with patch("app.api.v1.teacher_classrooms.ClassroomApplicationService") \
            as mock_service_cls:
        mock_service = MagicMock()
        mock_service.create_classroom.return_value = fake_classroom
        mock_service_cls.return_value = mock_service

        with patch("app.api.v1.teacher_classrooms.get_current_teacher",
                   return_value=teacher), \
             patch("app.api.v1.teacher_classrooms.get_unit_of_work",
                   return_value=mock_uow):
            from app.schemas.investigation import ClassroomCreateRequest
            payload = ClassroomCreateRequest(
                name="New Classroom",
                grade_level="10",
                academic_year="2026-27",
            )
            result = _run(create_classroom(
                payload=payload, actor=teacher, unit_of_work=mock_uow))

    assert result.name == "New Classroom"
    assert result.grade_level == "10"


# ------------------------------------------------------------------
# Teacher investigations API
# ------------------------------------------------------------------


def test_list_sessions_returns_investigation_views():
    """list_sessions endpoint returns investigation sessions."""
    teacher = _make_teacher()
    mock_uow = _make_mock_uow()

    fake_session = MagicMock()
    fake_session.session_id = uuid4()
    fake_session.classroom_id = None
    fake_session.title = "Pendulum Investigation"
    fake_session.experiment_key = "simple-pendulum"
    fake_session.experiment_version = "1.0.0"
    fake_session.access_mode = MagicMock()
    fake_session.access_mode.value = "shared_device"
    fake_session.status = MagicMock()
    fake_session.status.value = "active"
    fake_session.created_at = datetime.now(timezone.utc)
    fake_session.expires_at = datetime.now(timezone.utc)
    fake_session.started_at = None
    fake_session.paused_at = None
    fake_session.closed_at = None
    fake_session.owner_actor_id = teacher.actor_id

    mock_uow.investigation.list_sessions_by_owner.return_value = [fake_session]

    with patch("app.api.v1.investigation_sessions.require_owned_session",
               return_value=fake_session), \
         patch("app.api.v1.investigation_sessions._session_view") \
            as mock_session_view:
        mock_session_view.return_value.model_dump.return_value = {
            "session_id": str(fake_session.session_id),
            "title": "Pendulum Investigation",
            "status": "active",
        }

        with patch("app.api.v1.investigation_sessions.get_current_teacher",
                   return_value=teacher), \
             patch("app.api.v1.investigation_sessions.get_unit_of_work",
                   return_value=mock_uow):
            result = _run(list_sessions(
                classroom_id=None, actor=teacher, unit_of_work=mock_uow))

    assert len(result) == 1


# ------------------------------------------------------------------
# Teacher reviews API
# ------------------------------------------------------------------


def test_review_queue_returns_pending_items():
    """review_queue endpoint returns items pending review."""
    teacher = _make_teacher()
    mock_uow = _make_mock_uow()

    with patch("app.api.v1.teacher_reviews.TeacherReviewApplicationService") \
            as mock_service_cls:
        mock_service = MagicMock()
        mock_service.get_queue.return_value = [
            {
                "experiment_id": uuid4(),
                "session_id": uuid4(),
                "group_id": uuid4(),
                "group_name": "Group 1",
                "session_title": "Pendulum Lab",
                "classroom_name": "Grade 9",
                "submitted_at": datetime.now(timezone.utc),
                "revision_number": 1,
                "attempt_status": "submitted",
                "latest_decision": None,
            }
        ]
        mock_service_cls.return_value = mock_service

        with patch("app.api.v1.teacher_reviews.get_current_teacher",
                   return_value=teacher), \
             patch("app.api.v1.teacher_reviews.get_unit_of_work",
                   return_value=mock_uow):
            result = _run(review_queue(
                classroom_id=None, session_id=None, review_status=None,
                actor=teacher, unit_of_work=mock_uow))

    assert len(result) == 1
    assert result[0]["group_name"] == "Group 1"
    assert result[0]["attempt_status"] == "submitted"


def test_review_history_returns_reviewed_items():
    """review_history endpoint returns previously reviewed items."""
    teacher = _make_teacher()
    mock_uow = _make_mock_uow()

    with patch("app.api.v1.teacher_reviews.TeacherReviewApplicationService") \
            as mock_service_cls:
        mock_service = MagicMock()
        mock_service.get_history.return_value = []
        mock_service_cls.return_value = mock_service

        with patch("app.api.v1.teacher_reviews.get_current_teacher",
                   return_value=teacher), \
             patch("app.api.v1.teacher_reviews.get_unit_of_work",
                   return_value=mock_uow):
            result = _run(review_history(
                actor=teacher, unit_of_work=mock_uow))

    assert result == []
