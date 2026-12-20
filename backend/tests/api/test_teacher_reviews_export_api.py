"""API tests for the teacher review export endpoints.

Covers classroom CSV/PDF exports (including empty data), authorization,
not-found, missing/invalid parameters, plus the teacher-overview and
student-experiment export paths. Repositories are mocked; the real export
service is always exercised so a missing exporter fails the test.
"""

import base64
from datetime import datetime, timezone
from unittest.mock import MagicMock, patch
from uuid import uuid4

import pytest
from fastapi import HTTPException

from app.api.v1.teacher_reviews import (
    export_report_csv,
    export_report_pdf,
    export_teacher_overview_pdf,
)
from app.models.identity import Actor, ActorStatus, ActorType

NOW = datetime(2026, 12, 21, 12, 0, tzinfo=timezone.utc)


def _teacher() -> Actor:
    return Actor(
        actor_id=uuid4(),
        actor_type=ActorType.TEACHER,
        display_name="Dr. Rao",
        status=ActorStatus.ACTIVE,
        user_id=uuid4(),
    )


def _classroom(owner_actor_id, name="Grade 9 Physics"):
    classroom = MagicMock()
    classroom.classroom_id = uuid4()
    classroom.owner_actor_id = owner_actor_id
    classroom.name = name
    classroom.grade_level = "9"
    classroom.academic_year = "2026-27"
    return classroom


def _session():
    session = MagicMock()
    session.session_id = uuid4()
    session.title = "Pendulum Investigation"
    session.status.value = "active"
    session.access_mode.value = "shared_device"
    session.experiment_key = "simple-pendulum"
    session.experiment_version = "1.0.0"
    session.started_at = NOW
    session.closed_at = None
    return session


def _uow(classroom=None, sessions=None):
    uow = MagicMock()
    uow.investigation.get_classroom_by_id.return_value = classroom
    uow.investigation.list_sessions_by_classroom.return_value = sessions or []
    return uow


def _overview():
    return {
        "teacher_name": "Dr. Rao",
        "active_investigations": 1,
        "total_classrooms": 2,
        "total_groups": 4,
        "pending_reviews": 1,
        "reviewed_submissions": 3,
        "completed_investigations": 1,
        "recent_investigations": [],
        "pending_review_items": [],
    }


# ------------------------------------------------------------------
# Classroom CSV export
# ------------------------------------------------------------------


def test_classroom_csv_export_returns_base64_csv():
    teacher = _teacher()
    classroom = _classroom(teacher.actor_id)
    session = _session()
    uow = _uow(classroom, [session])

    with patch(
        "app.services.classroom_results_application.TeacherReviewApplicationService"
    ) as review_service_cls:
        review_service_cls.return_value.session_results.return_value = {
            "total_groups": 3,
            "started_groups": 3,
            "submitted_groups": 2,
            "accepted_groups": 1,
            "returned_groups": 1,
            "rejected_groups": 0,
            "pending_reviews": 1,
        }
        result = export_report_csv(
            report_type="classroom",
            classroom_id=classroom.classroom_id,
            experiment_id=None,
            actor=teacher,
            unit_of_work=uow,
        )

    assert result["filename"] == "classroom_report.csv"
    csv_text = base64.b64decode(result["csv_base64"]).decode("utf-8")
    assert "PRITHVI LAB Classroom Investigation Summary" in csv_text
    assert "Grade 9 Physics" in csv_text
    assert "Pendulum Investigation" in csv_text
    assert str(classroom.classroom_id) in csv_text


def test_classroom_csv_export_with_empty_data():
    teacher = _teacher()
    classroom = _classroom(teacher.actor_id, name="Empty Classroom")
    uow = _uow(classroom, [])

    result = export_report_csv(
        report_type="classroom",
        classroom_id=classroom.classroom_id,
        experiment_id=None,
        actor=teacher,
        unit_of_work=uow,
    )

    csv_text = base64.b64decode(result["csv_base64"]).decode("utf-8")
    assert "Empty Classroom" in csv_text
    assert "Total Investigations,0" in csv_text
    # Header row is present but no investigation rows follow it.
    lines = csv_text.strip().splitlines()
    header_index = next(
        index for index, line in enumerate(lines) if line.startswith("Session ID")
    )
    assert header_index == len(lines) - 1


# ------------------------------------------------------------------
# Classroom PDF export
# ------------------------------------------------------------------


def test_classroom_pdf_export_returns_pdf_bytes():
    teacher = _teacher()
    classroom = _classroom(teacher.actor_id)
    uow = _uow(classroom, [])

    result = export_report_pdf(
        report_type="classroom",
        classroom_id=classroom.classroom_id,
        experiment_id=None,
        actor=teacher,
        unit_of_work=uow,
    )

    assert result["filename"] == "classroom_report.pdf"
    assert base64.b64decode(result["pdf_base64"]).startswith(b"%PDF-")


# ------------------------------------------------------------------
# Authorization and parameters
# ------------------------------------------------------------------


def test_classroom_export_forbidden_for_other_owner():
    teacher = _teacher()
    classroom = _classroom(uuid4())  # owned by someone else
    uow = _uow(classroom, [])

    with pytest.raises(HTTPException) as excinfo:
        export_report_csv(
            report_type="classroom",
            classroom_id=classroom.classroom_id,
            experiment_id=None,
            actor=teacher,
            unit_of_work=uow,
        )

    assert excinfo.value.status_code == 403


def test_classroom_export_not_found():
    teacher = _teacher()
    uow = _uow(None, [])

    with pytest.raises(HTTPException) as excinfo:
        export_report_pdf(
            report_type="classroom",
            classroom_id=uuid4(),
            experiment_id=None,
            actor=teacher,
            unit_of_work=uow,
        )

    assert excinfo.value.status_code == 404


def test_classroom_export_requires_classroom_id():
    teacher = _teacher()
    uow = _uow(None, [])

    with pytest.raises(HTTPException) as excinfo:
        export_report_csv(
            report_type="classroom",
            classroom_id=None,
            experiment_id=None,
            actor=teacher,
            unit_of_work=uow,
        )

    assert excinfo.value.status_code == 400


def test_invalid_report_type_is_rejected():
    teacher = _teacher()
    uow = _uow(None, [])

    with pytest.raises(HTTPException) as csv_error:
        export_report_csv(
            report_type="bogus",
            classroom_id=None,
            experiment_id=None,
            actor=teacher,
            unit_of_work=uow,
        )
    assert csv_error.value.status_code == 400

    with pytest.raises(HTTPException) as pdf_error:
        export_report_pdf(
            report_type="bogus",
            classroom_id=None,
            experiment_id=None,
            actor=teacher,
            unit_of_work=uow,
        )
    assert pdf_error.value.status_code == 400


# ------------------------------------------------------------------
# Teacher overview exports
# ------------------------------------------------------------------


def test_teacher_overview_csv_export():
    teacher = _teacher()
    uow = _uow(None, [])

    with patch(
        "app.api.v1.teacher_reviews.TeacherOverviewApplicationService"
    ) as service_cls:
        service_cls.return_value.get_overview.return_value = _overview()
        result = export_report_csv(
            report_type="teacher_overview",
            classroom_id=None,
            experiment_id=None,
            actor=teacher,
            unit_of_work=uow,
        )

    csv_text = base64.b64decode(result["csv_base64"]).decode("utf-8")
    assert "PRITHVI LAB Teacher Overview" in csv_text
    assert "Dr. Rao" in csv_text


def test_teacher_overview_pdf_export():
    teacher = _teacher()
    uow = _uow(None, [])

    with patch(
        "app.api.v1.teacher_reviews.TeacherOverviewApplicationService"
    ) as service_cls:
        service_cls.return_value.get_overview.return_value = _overview()
        result = export_teacher_overview_pdf(
            actor=teacher,
            unit_of_work=uow,
        )

    assert result["filename"] == "teacher_overview_report.pdf"
    assert base64.b64decode(result["pdf_base64"]).startswith(b"%PDF-")


# ------------------------------------------------------------------
# Student experiment exports
# ------------------------------------------------------------------


def _detail(experiment_id, session_id):
    return {
        "experiment_id": experiment_id,
        "session_id": session_id,
        "session_title": "Pendulum Investigation",
        "experiment_type": "simple-pendulum",
        "attempt_status": "submitted",
        "submitted_at": NOW,
        "explanation": "Long enough explanation with evidence.",
        "prediction": {
            "submitted_at": NOW.isoformat(),
            "predicted_period_s": 2.0,
            "explanation": None,
            "confidence": 0.5,
        },
        "theory": None,
        "simulation": None,
        "trials": [],
        "measurement": None,
        "calorimetry": None,
        "results": None,
    }


def test_student_experiment_export_requires_experiment_id():
    teacher = _teacher()
    uow = _uow(None, [])

    with pytest.raises(HTTPException) as excinfo:
        export_report_csv(
            report_type="student_experiment",
            classroom_id=None,
            experiment_id=None,
            actor=teacher,
            unit_of_work=uow,
        )

    assert excinfo.value.status_code == 400


def test_student_experiment_csv_export():
    teacher = _teacher()
    experiment_id = uuid4()
    session_id = uuid4()
    uow = _uow(None, [])

    experiment = MagicMock()
    experiment.configuration = None
    experiment.measurement_configuration = None
    experiment.experiment_type.is_bisection = False
    uow.experiments.get_by_id.return_value = experiment

    with patch(
        "app.api.v1.teacher_reviews.TeacherReviewApplicationService"
    ) as service_cls:
        service_cls.return_value.get_detail.return_value = _detail(
            experiment_id, session_id
        )
        result = export_report_csv(
            report_type="student_experiment",
            classroom_id=None,
            experiment_id=experiment_id,
            actor=teacher,
            unit_of_work=uow,
        )

    csv_text = base64.b64decode(result["csv_base64"]).decode("utf-8")
    assert "PRITHVI LAB Student Experiment Report" in csv_text
    assert str(experiment_id) in csv_text
    assert "Predicted Value,2.0" in csv_text
