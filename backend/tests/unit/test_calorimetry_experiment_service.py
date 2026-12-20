"""Calorimetry experiment service tests.

Uses a mocked Unit of Work: no database is touched and no student
records are created or modified.
"""

from datetime import datetime, timezone
from unittest.mock import MagicMock
from uuid import uuid4

import pytest

from app.core.domain_errors import ConflictError, NotFoundError
from app.models.classroom import GroupStatus
from app.models.experiment import (
    Experiment,
    ExperimentStatus,
    ExperimentType,
    PendulumConfiguration,
)
from app.models.identity import Actor, ActorStatus, ActorType
from app.services.calorimetry_experiment import CalorimetryExperimentService

NOW = datetime(2026, 12, 20, 10, 0, tzinfo=timezone.utc)


def _student() -> Actor:
    return Actor(
        actor_id=uuid4(),
        actor_type=ActorType.STUDENT,
        display_name="Asha",
        status=ActorStatus.ACTIVE,
        user_id=None,
    )


def _group(actor: Actor) -> MagicMock:
    group = MagicMock()
    group.group_id = uuid4()
    group.status = GroupStatus.ACTIVE
    group.accepts_new_members.return_value = True
    return group


def _uow(actor: Actor, group: MagicMock) -> MagicMock:
    membership = MagicMock()
    membership.is_active = True
    membership.group_id = group.group_id
    membership.actor_id = actor.actor_id

    uow = MagicMock()
    uow.groups.get_by_id_for_update.return_value = group
    uow.groups.get_by_id.return_value = group
    uow.groups.get_membership.return_value = membership
    return uow


_SPECIFICATION = {
    "solution_mass_g": 100.0,
    "specific_heat_capacity_j_g_k": 4.18,
    "calorimeter_heat_capacity_j_k": 27.5,
    "acid_concentration_mol_l": 1.0,
    "acid_volume_ml": 50.0,
    "base_concentration_mol_l": 1.0,
    "base_volume_ml": 50.0,
}


def _create(service, actor, group, **overrides):
    values = {"title": "Calorimetry Investigation", **_SPECIFICATION}
    values.update(overrides)
    return service.create_experiment(actor, group.group_id, **values)


def test_create_without_specification_starts_empty():
    actor = _student()
    group = _group(actor)
    service = CalorimetryExperimentService(_uow(actor, group))

    experiment = service.create_experiment(
        actor, group.group_id, title="Calorimetry Investigation"
    )

    assert experiment.experiment_type is ExperimentType.SOLUTION_CALORIMETRY
    assert experiment.calorimetry_configuration is None
    assert experiment.configuration is None
    assert experiment.status is ExperimentStatus.DRAFT
    assert experiment.revision_number == 1


def test_create_with_specification_stores_it():
    actor = _student()
    group = _group(actor)
    service = CalorimetryExperimentService(_uow(actor, group))

    experiment = _create(service, actor, group)

    assert experiment.calorimetry_configuration.solution_mass_g == 100.0
    assert (
        experiment.calorimetry_configuration.calorimeter_heat_capacity_j_k
        == 27.5
    )


def test_create_with_incomplete_specification_is_rejected():
    actor = _student()
    group = _group(actor)
    service = CalorimetryExperimentService(_uow(actor, group))

    with pytest.raises(ValueError, match="missing"):
        service.create_experiment(
            actor,
            group.group_id,
            title="Calorimetry",
            solution_mass_g=100.0,
        )


def test_update_configuration_completes_the_specification():
    actor = _student()
    group = _group(actor)
    uow = _uow(actor, group)
    service = CalorimetryExperimentService(uow)
    experiment = service.create_experiment(
        actor, group.group_id, title="Calorimetry"
    )
    uow.experiments.get_by_id_for_update.return_value = experiment

    updated = service.update_configuration(
        experiment.experiment_id, actor, **_SPECIFICATION
    )

    assert updated.calorimetry_configuration.solution_mass_g == 100.0
    assert updated.revision_number == 2
    uow.experiment_revisions.save_revision.assert_called_once()


def test_configuration_locks_after_first_observation():
    actor = _student()
    group = _group(actor)
    uow = _uow(actor, group)
    service = CalorimetryExperimentService(uow)
    experiment = _create(service, actor, group)
    uow.experiments.get_by_id_for_update.return_value = experiment

    experiment = service.add_observation(
        experiment.experiment_id,
        actor,
        initial_temperature_c=25.0,
        final_temperature_c=31.0,
    )
    uow.experiments.get_by_id_for_update.return_value = experiment

    with pytest.raises(ConflictError, match="locked"):
        service.update_configuration(
            experiment.experiment_id, actor, solution_mass_g=120.0
        )


def test_add_observation_requires_specification():
    actor = _student()
    group = _group(actor)
    uow = _uow(actor, group)
    service = CalorimetryExperimentService(uow)
    experiment = service.create_experiment(
        actor, group.group_id, title="Calorimetry"
    )
    uow.experiments.get_by_id_for_update.return_value = experiment

    with pytest.raises(ConflictError, match="specification"):
        service.add_observation(
            experiment.experiment_id,
            actor,
            initial_temperature_c=25.0,
            final_temperature_c=31.0,
        )


def test_add_observation_preserves_raw_temperatures():
    actor = _student()
    group = _group(actor)
    uow = _uow(actor, group)
    service = CalorimetryExperimentService(uow)
    experiment = _create(service, actor, group)
    uow.experiments.get_by_id_for_update.return_value = experiment

    updated = service.add_observation(
        experiment.experiment_id,
        actor,
        initial_temperature_c=25.0,
        final_temperature_c=31.0,
        note="corrected for cooling",
    )

    observation = updated.calorimetry_observations[-1]
    assert observation.initial_temperature_c == 25.0
    assert observation.final_temperature_c == 31.0
    assert observation.note == "corrected for cooling"
    assert updated.status is ExperimentStatus.IN_PROGRESS
    assert updated.revision_number == 2


def test_observation_rejects_invalid_temperature():
    actor = _student()
    group = _group(actor)
    uow = _uow(actor, group)
    service = CalorimetryExperimentService(uow)
    experiment = _create(service, actor, group)
    uow.experiments.get_by_id_for_update.return_value = experiment

    with pytest.raises(ValueError):
        service.add_observation(
            experiment.experiment_id,
            actor,
            initial_temperature_c=-300.0,
            final_temperature_c=31.0,
        )


def test_duplicate_trial_number_is_rejected():
    actor = _student()
    group = _group(actor)
    uow = _uow(actor, group)
    service = CalorimetryExperimentService(uow)
    experiment = _create(service, actor, group)
    uow.experiments.get_by_id_for_update.return_value = experiment

    first = service.add_observation(
        experiment.experiment_id,
        actor,
        initial_temperature_c=25.0,
        final_temperature_c=31.0,
        trial_number=1,
    )
    uow.experiments.get_by_id_for_update.return_value = first

    with pytest.raises(ConflictError, match="already exists"):
        service.add_observation(
            experiment.experiment_id,
            actor,
            initial_temperature_c=26.0,
            final_temperature_c=32.0,
            trial_number=1,
        )


def test_submit_requires_prediction_and_observation():
    actor = _student()
    group = _group(actor)
    uow = _uow(actor, group)
    service = CalorimetryExperimentService(uow)
    experiment = _create(service, actor, group)
    uow.experiments.get_by_id_for_update.return_value = experiment

    with pytest.raises(ConflictError, match="prediction"):
        service.submit_experiment(
            experiment.experiment_id, actor, reason=None
        )


def test_submit_completes_with_full_evidence():
    actor = _student()
    group = _group(actor)
    uow = _uow(actor, group)
    service = CalorimetryExperimentService(uow)
    experiment = _create(service, actor, group)

    uow.experiments.get_by_id_for_update.return_value = experiment
    experiment = service.save_prediction(
        experiment.experiment_id,
        actor,
        predicted_molar_enthalpy_kj_mol=-55.0,
        explanation="Strong acid/base, about -55.8.",
        confidence=0.7,
    )
    uow.experiments.get_by_id_for_update.return_value = experiment
    experiment = service.add_observation(
        experiment.experiment_id,
        actor,
        initial_temperature_c=25.0,
        final_temperature_c=31.0,
    )
    uow.experiments.get_by_id_for_update.return_value = experiment

    submitted = service.submit_experiment(
        experiment.experiment_id, actor, reason=None
    )

    assert submitted.status is ExperimentStatus.SUBMITTED


def test_compute_results_uses_preserved_observations():
    actor = _student()
    group = _group(actor)
    uow = _uow(actor, group)
    service = CalorimetryExperimentService(uow)
    experiment = _create(service, actor, group)

    for initial, final in ((25.0, 31.0), (25.0, 30.9)):
        uow.experiments.get_by_id_for_update.return_value = experiment
        uow.experiments.get_by_id.return_value = experiment
        experiment = service.add_observation(
            experiment.experiment_id,
            actor,
            initial_temperature_c=initial,
            final_temperature_c=final,
        )

    uow.experiments.get_by_id.return_value = experiment
    results = service.compute_results(experiment.experiment_id, actor)

    assert results["number_of_observations"] == 2
    assert results["limiting_reagent"] == "equal"
    assert results["moles_neutralized_mol"] == pytest.approx(0.05)
    # First observation: q = 100 x 4.18 x 6 + 27.5 x 6 = 2673 J,
    # dH = -2673 / 0.05 / 1000 = -53.46 kJ/mol.
    assert results["observation_results"][0][
        "molar_enthalpy_kj_mol"
    ] == pytest.approx(-53.46)
    assert results["mean_molar_enthalpy_kj_mol"] < 0
    assert results["standard_deviation_kj_mol"] is not None


def test_calorimetry_service_rejects_pendulum_experiment():
    actor = _student()
    group = _group(actor)
    uow = _uow(actor, group)
    service = CalorimetryExperimentService(uow)

    pendulum = Experiment(
        experiment_id=uuid4(),
        group_id=group.group_id,
        title="Pendulum",
        configuration=PendulumConfiguration(length_m=1.0),
        created_at=NOW,
        updated_at=NOW,
    )
    uow.experiments.get_by_id_for_update.return_value = pendulum

    with pytest.raises(NotFoundError):
        service.add_observation(
            pendulum.experiment_id,
            actor,
            initial_temperature_c=25.0,
            final_temperature_c=26.0,
        )
