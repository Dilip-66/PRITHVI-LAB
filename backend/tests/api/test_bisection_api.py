"""API tests for Bisection Method experiment endpoints."""

from datetime import datetime, timezone
from unittest.mock import MagicMock
from uuid import uuid4

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.api.dependencies import get_current_actor, get_unit_of_work
from app.api.v1.experiments import router
from app.models.classroom import GroupStatus
from app.models.experiment import (
    BisectionConfiguration,
    BisectionIteration,
    BisectionPrediction,
    BisectionResult,
    Experiment,
    ExperimentStatus,
    ExperimentType,
)
from app.models.identity import Actor, ActorType

NOW = datetime(2026, 12, 20, 12, 0, tzinfo=timezone.utc)


@pytest.fixture
def student():
    return Actor(actor_id=uuid4(), actor_type=ActorType.STUDENT, display_name="Student A")


@pytest.fixture
def group():
    g = MagicMock()
    g.group_id = uuid4()
    g.status = GroupStatus.ACTIVE
    g.accepts_new_members.return_value = True
    return g


@pytest.fixture
def membership(student, group):
    m = MagicMock()
    m.is_active = True
    m.group_id = group.group_id
    m.actor_id = student.actor_id
    return m


def _bisection_experiment(group_id, *, with_config=False, with_result=False, with_prediction=False, status=ExperimentStatus.DRAFT):
    config = (
        BisectionConfiguration(
            expression="x**3 - x - 2",
            lower_bound=1.0,
            upper_bound=2.0,
            tolerance=0.001,
            max_iterations=50,
        )
        if with_config
        else None
    )
    prediction = (
        BisectionPrediction(submitted_at=NOW, predicted_root=1.5, explanation="middle", confidence=0.6)
        if with_prediction
        else None
    )
    result = (
        BisectionResult(
            root=1.521484375,
            residual=-0.000000,
            absolute_residual=0.0,
            converged=True,
            convergence_status="converged",
            termination_reason="tolerance_reached",
            iterations=[
                BisectionIteration(
                    iteration=1,
                    left_endpoint=1.0,
                    right_endpoint=2.0,
                    midpoint=1.5,
                    f_left=-2.0,
                    f_right=4.0,
                    f_mid=-0.125,
                    interval_width=1.0,
                    error_estimate=0.5,
                )
            ],
            final_lower=1.5,
            final_upper=2.0,
            final_interval_width=0.5,
            error_estimate=0.0005,
        )
        if with_result
        else None
    )
    return Experiment(
        experiment_id=uuid4(),
        group_id=group_id,
        title="Bisection Method Investigation",
        configuration=None,
        created_at=NOW,
        updated_at=NOW,
        status=status,
        revision_number=1,
        experiment_type=ExperimentType.BISECTION_METHOD,
        bisection_configuration=config,
        bisection_prediction=prediction,
        bisection_result=result,
        explanation="My explanation",
    )


@pytest.fixture
def api(student, group, membership):
    mock_uow = MagicMock()
    mock_uow.__enter__.return_value = mock_uow
    mock_uow.__exit__.return_value = False
    mock_uow.groups.get_by_id_for_update.return_value = group
    mock_uow.groups.get_by_id.return_value = group
    mock_uow.groups.get_membership.return_value = membership

    def override_uow():
        yield mock_uow

    app = FastAPI()
    app.include_router(router, prefix="/experiments")
    app.dependency_overrides[get_unit_of_work] = override_uow
    app.dependency_overrides[get_current_actor] = lambda: student
    return TestClient(app), mock_uow


def test_create_bisection_experiment(api):
    client, mock_uow = api
    response = client.post(
        f"/experiments/groups/{uuid4()}/bisection",
        json={
            "title": "Bisection Method Investigation",
            "configuration": {
                "expression": "x**3 - x - 2",
                "lower_bound": 1.0,
                "upper_bound": 2.0,
                "tolerance": 0.001,
                "max_iterations": 50,
            },
        },
    )
    assert response.status_code == 201
    body = response.json()
    assert body["experiment_type"] == "bisection-method"
    assert body["configuration"]["expression"] == "x**3 - x - 2"
    assert body["status"] == "draft"
    mock_uow.experiments.save.assert_called_once()


def test_update_bisection_configuration(api, group):
    client, mock_uow = api
    experiment = _bisection_experiment(group.group_id, with_config=False)
    mock_uow.experiments.get_by_id.return_value = experiment
    mock_uow.experiments.get_by_id_for_update.return_value = experiment

    response = client.put(
        f"/experiments/{experiment.experiment_id}/bisection-configuration",
        json={
            "expression": "x - 0.5",
            "lower_bound": 0.0,
            "upper_bound": 1.0,
            "tolerance": 0.01,
            "max_iterations": 25,
        },
    )
    assert response.status_code == 200
    body = response.json()
    assert body["configuration"]["expression"] == "x - 0.5"
    assert body["configuration"]["max_iterations"] == 25


def test_save_bisection_prediction(api, group):
    client, mock_uow = api
    experiment = _bisection_experiment(group.group_id, with_config=True)
    mock_uow.experiments.get_by_id.return_value = experiment
    mock_uow.experiments.get_by_id_for_update.return_value = experiment

    response = client.put(
        f"/experiments/{experiment.experiment_id}/bisection-prediction",
        json={"predicted_root": 1.5, "explanation": "midpoint", "confidence": 0.7},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["prediction"]["predicted_root"] == 1.5
    assert body["prediction"]["confidence"] == 0.7


def test_run_bisection(api, group):
    client, mock_uow = api
    experiment = _bisection_experiment(group.group_id, with_config=False)
    mock_uow.experiments.get_by_id.return_value = experiment
    mock_uow.experiments.get_by_id_for_update.return_value = experiment

    response = client.post(
        f"/experiments/{experiment.experiment_id}/bisection-run",
        json={
            "expression": "x**3 - x - 2",
            "lower_bound": 1.0,
            "upper_bound": 2.0,
            "tolerance": 0.001,
            "max_iterations": 50,
        },
    )
    assert response.status_code == 200
    body = response.json()
    assert body["result"]["converged"] is True
    assert body["result"]["error_estimate"] <= 0.001
    assert len(body["result"]["iterations"]) > 0
    row = body["result"]["iterations"][0]
    assert {"iteration", "left_endpoint", "right_endpoint", "midpoint", "f_left", "f_right", "f_mid", "interval_width", "error_estimate"} <= set(row.keys())


def test_run_bisection_invalid_interval_returns_422(api, group):
    client, mock_uow = api
    experiment = _bisection_experiment(group.group_id, with_config=False)
    mock_uow.experiments.get_by_id.return_value = experiment
    mock_uow.experiments.get_by_id_for_update.return_value = experiment

    response = client.post(
        f"/experiments/{experiment.experiment_id}/bisection-run",
        json={
            "expression": "x**2 + 1",
            "lower_bound": -1.0,
            "upper_bound": 1.0,
            "tolerance": 0.01,
            "max_iterations": 10,
        },
    )
    assert response.status_code == 422
    assert "opposite signs" in response.json()["detail"]


def test_get_bisection_results(api, group):
    client, mock_uow = api
    experiment = _bisection_experiment(group.group_id, with_config=True, with_result=True)
    mock_uow.experiments.get_by_id.return_value = experiment
    mock_uow.experiments.get_by_id_for_update.return_value = experiment

    response = client.get(f"/experiments/{experiment.experiment_id}/bisection-results")
    assert response.status_code == 200
    body = response.json()
    assert body["result"]["root"] == 1.521484375
    assert body["result"]["convergence_status"] == "converged"


def test_bisection_explanation_and_submit_flow(api, group):
    client, mock_uow = api
    experiment = _bisection_experiment(
        group.group_id,
        with_config=True,
        with_prediction=True,
        with_result=True,
    )
    mock_uow.experiments.get_by_id.return_value = experiment
    mock_uow.experiments.get_by_id_for_update.return_value = experiment

    explanation_response = client.put(
        f"/experiments/{experiment.experiment_id}/explanation",
        json={"explanation": "The interval brackets a sign change."},
    )
    assert explanation_response.status_code == 200
    assert explanation_response.json()["explanation"] == "The interval brackets a sign change."

    submit_response = client.post(
        f"/experiments/{experiment.experiment_id}/submit",
        json={"reason": "done"},
    )
    assert submit_response.status_code == 200
    body = submit_response.json()
    assert body["status"] == "submitted"


def test_bisection_results_require_group_membership(api, group):
    client, mock_uow = api
    experiment = _bisection_experiment(group.group_id, with_config=True, with_result=True)
    mock_uow.experiments.get_by_id.return_value = experiment
    membership = mock_uow.groups.get_membership.return_value
    membership.is_active = False

    response = client.get(f"/experiments/{experiment.experiment_id}/bisection-results")
    assert response.status_code == 403


def test_bisection_run_rejected_after_submission(api, group):
    client, mock_uow = api
    experiment = _bisection_experiment(
        group.group_id,
        with_config=True,
        status=ExperimentStatus.SUBMITTED,
    )
    mock_uow.experiments.get_by_id.return_value = experiment
    mock_uow.experiments.get_by_id_for_update.return_value = experiment

    response = client.post(
        f"/experiments/{experiment.experiment_id}/bisection-run",
        json={"tolerance": 0.01},
    )
    assert response.status_code == 409
