"""Isolation tests for the student portal projections.

The portal must never mix data between classrooms or students: an
account context only sees sessions of the classrooms it is an active
member of, and a group context resolves everything from its
authenticated workspace pass rather than a client-supplied id.
"""

from datetime import datetime, timezone
from unittest.mock import MagicMock
from uuid import uuid4

import pytest

from app.api.dependencies import StudentContext
from app.core.domain_errors import NotFoundError
from app.models.identity import Actor, ActorStatus, ActorType
from app.services.student_portal_application import (
    StudentPortalApplicationService,
)

NOW = datetime(2026, 12, 20, 10, 0, tzinfo=timezone.utc)


def _student(name: str = "Asha") -> Actor:
    return Actor(
        actor_id=uuid4(),
        actor_type=ActorType.STUDENT,
        display_name=name,
        status=ActorStatus.ACTIVE,
        user_id=uuid4(),
    )


def _classroom(name: str) -> MagicMock:
    classroom = MagicMock()
    classroom.classroom_id = uuid4()
    classroom.name = name
    classroom.grade_level = "9"
    classroom.academic_year = "2026-27"
    return classroom


def _membership(classroom: MagicMock) -> MagicMock:
    membership = MagicMock()
    membership.membership_id = uuid4()
    membership.classroom_id = classroom.classroom_id
    membership.joined_at = NOW
    return membership


def _session(title: str, experiment_key: str = "simple-pendulum") -> MagicMock:
    session = MagicMock()
    session.session_id = uuid4()
    session.title = title
    session.experiment_key = experiment_key
    session.status.value = "active"
    session.started_at = NOW
    session.created_at = NOW
    return session


def _account_ctx(actor: Actor, classroom: MagicMock) -> StudentContext:
    return StudentContext(
        actor=actor,
        token=None,
        kind="account",
        memberships=((_membership(classroom), classroom),),
    )


def _uow_with_sessions(sessions_by_classroom: dict) -> MagicMock:
    uow = MagicMock()
    uow.investigation.list_sessions_by_classroom.side_effect = (
        lambda classroom_id: sessions_by_classroom.get(classroom_id, [])
    )
    return uow


def test_account_dashboard_only_lists_own_classroom_sessions():
    """A student in classroom A never sees classroom B's investigations."""
    classroom_a = _classroom("Grade 9 Physics")
    classroom_b = _classroom("Grade 10 Chemistry")
    session_a = _session("Physics Block A")
    session_b = _session("Chemistry Block B")

    uow = _uow_with_sessions(
        {
            classroom_a.classroom_id: [session_a],
            classroom_b.classroom_id: [session_b],
        }
    )

    service = StudentPortalApplicationService(uow)
    dashboard = service.dashboard(_account_ctx(_student(), classroom_a))

    titles = [item["session_title"] for item in dashboard["assigned_experiments"]]
    assert titles == ["Physics Block A"]
    assert "Chemistry Block B" not in titles
    assert dashboard["counts"]["assigned"] == 1

    # The other classroom was never even queried.
    uow.investigation.list_sessions_by_classroom.assert_called_once_with(
        classroom_a.classroom_id
    )


def test_account_assignment_detail_rejects_foreign_session_id():
    """Guessing another classroom's assignment id must 404, not leak it."""
    classroom_a = _classroom("Grade 9 Physics")
    session_a = _session("Physics Block A")
    foreign_session = _session("Chemistry Block B")

    uow = _uow_with_sessions({classroom_a.classroom_id: [session_a]})
    service = StudentPortalApplicationService(uow)
    ctx = _account_ctx(_student(), classroom_a)

    with pytest.raises(NotFoundError):
        service.get_assignment(ctx, str(foreign_session.session_id))


def test_group_dashboard_resolves_from_the_authenticated_pass_only():
    """Group data comes from the pass token, never a caller-supplied id."""
    actor = _student()
    token = MagicMock()
    token.session_id = uuid4()
    token.group_id = uuid4()
    token.runner_actor_id = actor.actor_id

    session = _session("Physics Block A")
    session.access_mode.value = "shared_device"
    session.classroom_id = None

    group = MagicMock()
    group.group_id = token.group_id
    group.name = "Group Alpha"

    uow = MagicMock()
    uow.investigation.get_investigation_session.return_value = session
    uow.groups.get_by_id.return_value = group
    uow.groups.list_memberships.return_value = []
    uow.investigation.get_latest_experiment_by_group.return_value = None

    ctx = StudentContext(actor=actor, token=token, kind="group")
    dashboard = StudentPortalApplicationService(uow).dashboard(ctx)

    assert dashboard["kind"] == "group"
    assert dashboard["student"]["group_name"] == "Group Alpha"

    uow.investigation.get_investigation_session.assert_called_once_with(
        token.session_id
    )
    uow.groups.get_by_id.assert_called_once_with(token.group_id)
    uow.investigation.get_latest_experiment_by_group.assert_called_once_with(
        token.session_id, token.group_id
    )
