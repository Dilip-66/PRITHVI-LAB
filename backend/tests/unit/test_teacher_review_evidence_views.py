"""Regression tests for teacher-review evidence views.

A review page must never fail because an evidence view helper is missing
or raises. These tests exercise the real ``get_detail`` assembly plus the
``_bisection_view`` / ``_calorimetry_view`` helpers, which is exactly the
path that previously raised ``NameError: _bisection_view`` and turned
every review detail request into a 500.
"""

from datetime import datetime, timezone
from unittest.mock import MagicMock
from uuid import uuid4

import pytest

from app.models.experiment import (
    BisectionConfiguration,
    BisectionIteration,
    BisectionPrediction,
    BisectionResult,
    Experiment,
    ExperimentType,
    PendulumConfiguration,
)
from app.models.identity import Actor, ActorStatus, ActorType
from app.services import teacher_review_application as review_module
from app.services.teacher_review_application import (
    TeacherReviewApplicationService,
    _bisection_view,
    _calorimetry_view,
)

NOW = datetime(2026, 12, 21, 12, 0, tzinfo=timezone.utc)


def _teacher() -> Actor:
    return Actor(
        actor_id=uuid4(),
        actor_type=ActorType.TEACHER,
        display_name="Dr. Rao",
        status=ActorStatus.ACTIVE,
        user_id=uuid4(),
    )


def _experiment(**overrides) -> Experiment:
    fields = dict(
        experiment_id=uuid4(),
        group_id=uuid4(),
        title="Evidence view regression",
        configuration=None,
        created_at=NOW,
        updated_at=NOW,
    )
    fields.update(overrides)
    return Experiment(**fields)


def _bisection_result() -> BisectionResult:
    return BisectionResult(
        root=1.41421,
        residual=-0.00001,
        absolute_residual=0.00001,
        converged=True,
        convergence_status="converged",
        termination_reason="tolerance_reached",
        iterations=(
            BisectionIteration(
                iteration=1,
                left_endpoint=1.0,
                right_endpoint=2.0,
                midpoint=1.5,
                f_left=-1.0,
                f_right=2.0,
                f_mid=0.25,
                interval_width=1.0,
                error_estimate=0.5,
            ),
        ),
        final_lower=1.4,
        final_upper=1.5,
        final_interval_width=0.1,
        error_estimate=0.05,
    )


def _service_for(experiment: Experiment) -> TeacherReviewApplicationService:
    """A real service whose repository reads are stubbed out."""
    service = TeacherReviewApplicationService(MagicMock())
    service._load_owned_experiment = MagicMock(
        return_value=(experiment, MagicMock(), MagicMock())
    )
    service._reviews = MagicMock(return_value=[])
    service._revisions = MagicMock(return_value=[])
    service._runner_id = MagicMock(return_value=None)
    service._classroom_name = MagicMock(return_value=None)
    service._unit_of_work.investigation.list_role_assignments.return_value = []
    return service


def test_review_detail_for_pendulum_does_not_raise(monkeypatch):
    """The detail assembly must not reference undefined evidence helpers."""
    monkeypatch.setattr(
        review_module, "group_member_views", lambda *args, **kwargs: []
    )
    experiment = _experiment(
        experiment_type=ExperimentType.PENDULUM,
        configuration=PendulumConfiguration(length_m=1.0),
    )
    service = _service_for(experiment)

    detail = service.get_detail(_teacher(), experiment.experiment_id)

    assert detail["experiment_id"] == experiment.experiment_id
    assert detail["bisection"] is None
    assert detail["calorimetry"] is None
    assert "trials" in detail


def test_bisection_view_returns_preserved_evidence():
    experiment = _experiment(
        experiment_type=ExperimentType.BISECTION_METHOD,
        bisection_configuration=BisectionConfiguration(
            expression="x^2 - 2",
            lower_bound=1.0,
            upper_bound=2.0,
            tolerance=1e-6,
            max_iterations=50,
        ),
        bisection_prediction=BisectionPrediction(
            submitted_at=NOW,
            predicted_root=1.4,
            explanation="sqrt(2) is about 1.414",
        ),
        bisection_result=_bisection_result(),
    )

    view = _bisection_view(experiment)

    assert view is not None
    assert view["configuration"]["expression"] == "x^2 - 2"
    assert view["configuration"]["max_iterations"] == 50
    assert view["prediction"]["predicted_root"] == 1.4
    assert view["result"]["root"] == 1.41421
    assert view["result"]["iterations"][0]["midpoint"] == 1.5
    assert view["result"]["iterations"][0]["f_mid"] == 0.25


def test_bisection_view_is_none_for_pendulum():
    experiment = _experiment(
        experiment_type=ExperimentType.PENDULUM,
        configuration=PendulumConfiguration(length_m=1.0),
    )

    assert _bisection_view(experiment) is None


def test_calorimetry_view_is_none_for_bisection():
    experiment = _experiment(
        experiment_type=ExperimentType.BISECTION_METHOD,
        bisection_configuration=BisectionConfiguration(
            expression="x - 1",
            lower_bound=0.0,
            upper_bound=2.0,
            tolerance=1e-6,
        ),
    )

    assert _calorimetry_view(experiment) is None
