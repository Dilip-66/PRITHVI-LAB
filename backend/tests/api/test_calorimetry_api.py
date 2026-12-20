"""API tests for Solution Calorimetry experiment endpoints.

These tests exercise the HTTP layer with a mocked Unit of Work, so no
database is touched and no student records are created or modified.
"""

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
    CalorimetryConfiguration,
    CalorimetryObservation,
    CalorimetryPrediction,
    Experiment,
    ExperimentStatus,
    ExperimentType,
    TrialStatus,
)
from app.models.identity import Actor, ActorType

NOW = datetime(2026, 12, 20, 12, 0, tzinfo=timezone.utc)


@pytest.fixture
def student():
    return Actor(
        actor_id=uuid4(),
        actor_type=ActorType.STUDENT,
        display_name="Student A",
    )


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


def _calorimetry_experiment(
    group_id,
    *,
    with_config=False,
    with_prediction=False,
    with_observations=False,
    status=ExperimentStatus.DRAFT,
):
    configuration = (
        CalorimetryConfiguration(
            solution_mass_g=100.0,
            specific_heat_capacity_j_g_k=4.18,
            calorimeter_heat_capacity_j_k=27.5,
            acid_concentration_mol_l=1.0,
            acid_volume_ml=50.0,
            base_concentration_mol_l=1.0,
            base_volume_ml=50.0,
        )
        if with_config
        else None
    )
    prediction = (
        CalorimetryPrediction(
            submitted_at=NOW,
            predicted_molar_enthalpy_kj_mol=-55.0,
            explanation="Strong acid/base",
            confidence=0.7,
        )
        if with_prediction
        else None
    )
    observations = (
        (
            CalorimetryObservation(
                trial_number=1,
                initial_temperature_c=25.0,
                final_temperature_c=31.0,
                status=TrialStatus.VALID,
                created_at=NOW,
                note=None,
            ),
        )
        if with_observations
        else ()
    )
    return Experiment(
        experiment_id=uuid4(),
        group_id=group_id,
        title="Solution Calorimetry Investigation",
        configuration=None,
        created_at=NOW,
        updated_at=NOW,
        status=status,
        revision_number=1,
        experiment_type=ExperimentType.SOLUTION_CALORIMETRY,
        calorimetry_configuration=configuration,
        calorimetry_prediction=prediction,
        calorimetry_observations=observations,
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


def test_create_calorimetry_experiment(api):
    client, mock_uow = api
    response = client.post(
        f"/experiments/groups/{uuid4()}/calorimetry",
        json={
            "title": "Solution Calorimetry Investigation",
            "configuration": {
                "solution_mass_g": 100.0,
                "specific_heat_capacity_j_g_k": 4.18,
                "calorimeter_heat_capacity_j_k": 27.5,
                "acid_concentration_mol_l": 1.0,
                "acid_volume_ml": 50.0,
                "base_concentration_mol_l": 1.0,
                "base_volume_ml": 50.0,
            },
        },
    )
    assert response.status_code == 201
    body = response.json()
    assert body["experiment_type"] == "solution-calorimetry"
    assert body["configuration"]["solution_mass_g"] == 100.0
    assert body["configuration"]["limiting_reagent"] == "equal"
    assert body["configuration"]["moles_neutralized_mol"] == pytest.approx(0.05)
    assert body["status"] == "draft"
    mock_uow.experiments.save.assert_called_once()


def test_create_calorimetry_rejects_invalid_configuration(api):
    client, _ = api
    response = client.post(
        f"/experiments/groups/{uuid4()}/calorimetry",
        json={
            "configuration": {
                "solution_mass_g": -1.0,
                "specific_heat_capacity_j_g_k": 4.18,
                "acid_concentration_mol_l": 1.0,
                "acid_volume_ml": 50.0,
                "base_concentration_mol_l": 1.0,
                "base_volume_ml": 50.0,
            }
        },
    )
    assert response.status_code == 422


def test_update_calorimetry_configuration(api, group):
    client, mock_uow = api
    experiment = _calorimetry_experiment(group.group_id)
    mock_uow.experiments.get_by_id.return_value = experiment
    mock_uow.experiments.get_by_id_for_update.return_value = experiment

    response = client.put(
        f"/experiments/{experiment.experiment_id}/calorimetry-configuration",
        json={
            "solution_mass_g": 120.0,
            "specific_heat_capacity_j_g_k": 4.18,
            "calorimeter_heat_capacity_j_k": 20.0,
            "acid_concentration_mol_l": 1.0,
            "acid_volume_ml": 40.0,
            "base_concentration_mol_l": 1.0,
            "base_volume_ml": 60.0,
        },
    )
    assert response.status_code == 200
    body = response.json()
    assert body["configuration"]["solution_mass_g"] == 120.0
    assert body["configuration"]["limiting_reagent"] == "acid"
    assert body["configuration"]["moles_neutralized_mol"] == pytest.approx(0.04)


def test_save_calorimetry_prediction(api, group):
    client, mock_uow = api
    experiment = _calorimetry_experiment(group.group_id, with_config=True)
    mock_uow.experiments.get_by_id.return_value = experiment
    mock_uow.experiments.get_by_id_for_update.return_value = experiment

    response = client.put(
        f"/experiments/{experiment.experiment_id}/calorimetry-prediction",
        json={
            "predicted_molar_enthalpy_kj_mol": -55.0,
            "explanation": "Expect about -55 kJ/mol",
            "confidence": 0.7,
        },
    )
    assert response.status_code == 200
    body = response.json()
    assert body["prediction"]["predicted_molar_enthalpy_kj_mol"] == -55.0
    assert body["prediction"]["confidence"] == 0.7


def test_add_calorimetry_observation(api, group):
    client, mock_uow = api
    experiment = _calorimetry_experiment(group.group_id, with_config=True)
    mock_uow.experiments.get_by_id.return_value = experiment
    mock_uow.experiments.get_by_id_for_update.return_value = experiment

    response = client.post(
        f"/experiments/{experiment.experiment_id}/calorimetry-observations",
        json={
            "initial_temperature_c": 25.0,
            "final_temperature_c": 31.0,
            "trial_number": 1,
            "note": "corrected for cooling",
        },
    )
    assert response.status_code == 201
    body = response.json()
    assert len(body["observations"]) == 1
    assert body["observations"][0]["delta_t_c"] == pytest.approx(6.0)
    assert body["observations"][0]["note"] == "corrected for cooling"
    assert body["status"] == "in_progress"


def test_get_calorimetry_results(api, group):
    client, mock_uow = api
    experiment = _calorimetry_experiment(
        group.group_id,
        with_config=True,
        with_observations=True,
    )
    mock_uow.experiments.get_by_id.return_value = experiment
    mock_uow.experiments.get_by_id_for_update.return_value = experiment

    response = client.get(
        f"/experiments/{experiment.experiment_id}/calorimetry-results"
    )
    assert response.status_code == 200
    body = response.json()
    assert body["number_of_observations"] == 1
    assert body["limiting_reagent"] == "equal"
    assert body["moles_neutralized_mol"] == pytest.approx(0.05)
    # m*c*dT + C*dT = 100*4.18*6 + 27.5*6 = 2673 J;
    # dH = -2673 / 0.05 / 1000 = -53.46 kJ/mol.
    assert body["observation_results"][0][
        "molar_enthalpy_kj_mol"
    ] == pytest.approx(-53.46, rel=1e-6)


def test_submit_and_explanation_use_calorimetry_routing(api, group):
    client, mock_uow = api
    experiment = _calorimetry_experiment(
        group.group_id,
        with_config=True,
        with_prediction=True,
        with_observations=True,
    )
    mock_uow.experiments.get_by_id.return_value = experiment
    mock_uow.experiments.get_by_id_for_update.return_value = experiment

    explanation = client.put(
        f"/experiments/{experiment.experiment_id}/explanation",
        json={"explanation": "The temperature rise shows an exothermic reaction."},
    )
    assert explanation.status_code == 200
    assert explanation.json()["experiment_type"] == "solution-calorimetry"

    submitted = client.post(
        f"/experiments/{experiment.experiment_id}/submit",
        json={"reason": "ready for review"},
    )
    assert submitted.status_code == 200
    assert submitted.json()["status"] == "submitted"
