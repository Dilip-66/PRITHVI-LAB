"""Measurement experiment service tests.

Uses a mocked Unit of Work: no database is touched and no student
records are created or modified.
"""

from datetime import datetime, timezone
from decimal import Decimal
from unittest.mock import MagicMock
from uuid import uuid4

import pytest

from app.core.domain_errors import ConflictError, NotFoundError
from app.models.classroom import GroupStatus
from app.models.experiment import (
    Experiment,
    ExperimentStatus,
    ExperimentType,
    MeasurementInstrument,
    PendulumConfiguration,
)
from app.models.identity import Actor, ActorStatus, ActorType
from app.scientific_engine.measurement import MeasurementError
from app.services.measurement_experiment import MeasurementExperimentService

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


def _create_vernier(service: MeasurementExperimentService, actor: Actor, group: MagicMock, **overrides):
    values = {
        "title": "Vernier Investigation",
        "instrument": MeasurementInstrument.VERNIER_CALIPER,
        "zero_error_mm": 0.0,
    }
    values.update(overrides)
    return service.create_experiment(actor, group.group_id, **values)


def test_create_vernier_derives_least_count_from_specification():
    actor = _student()
    group = _group(actor)
    service = MeasurementExperimentService(_uow(actor, group))

    experiment = _create_vernier(
        service, actor, group,
        main_scale_division_mm=1.0,
        vernier_divisions=50,
    )

    assert experiment.experiment_type is ExperimentType.VERNIER_CALIPER
    assert experiment.measurement_configuration.least_count_mm == 0.02
    assert experiment.configuration is None
    assert experiment.status is ExperimentStatus.DRAFT
    assert experiment.revision_number == 1


def test_create_micrometer_derives_least_count_from_pitch():
    actor = _student()
    group = _group(actor)
    service = MeasurementExperimentService(_uow(actor, group))

    experiment = service.create_experiment(
        actor,
        group.group_id,
        title="Micrometer Investigation",
        instrument=MeasurementInstrument.MICROMETER,
        pitch_mm=0.5,
        thimble_divisions=100,
    )

    assert experiment.experiment_type is ExperimentType.MICROMETER
    assert experiment.measurement_configuration.least_count_mm == 0.005


def test_add_reading_preserves_raw_and_derives_corrected_values():
    actor = _student()
    group = _group(actor)
    uow = _uow(actor, group)
    service = MeasurementExperimentService(uow)
    experiment = _create_vernier(service, actor, group, zero_error_mm=0.04)
    uow.experiments.get_by_id_for_update.return_value = experiment

    updated = service.add_reading(
        experiment.experiment_id,
        actor,
        main_scale_reading_mm=24.0,
        scale_division=43,
    )

    reading = updated.measurement_readings[-1]
    # Raw inputs preserved exactly as entered.
    assert reading.main_scale_reading_mm == 24.0
    assert reading.scale_division == 43
    # Observed = 24 + 43 x 0.02 = 24.86; corrected = 24.86 - 0.04 = 24.82.
    assert reading.observed_mm == pytest.approx(24.86)
    assert reading.zero_error_mm == pytest.approx(0.04)
    assert reading.corrected_mm == pytest.approx(24.82)
    assert updated.status is ExperimentStatus.IN_PROGRESS
    assert updated.revision_number == 2
    uow.experiment_revisions.save_revision.assert_called_once()


def test_add_reading_with_negative_zero_error_adds_correction():
    actor = _student()
    group = _group(actor)
    uow = _uow(actor, group)
    service = MeasurementExperimentService(uow)
    experiment = _create_vernier(service, actor, group, zero_error_mm=-0.04)
    uow.experiments.get_by_id_for_update.return_value = experiment

    updated = service.add_reading(
        experiment.experiment_id,
        actor,
        main_scale_reading_mm=24.0,
        scale_division=43,
    )

    # Corrected = 24.86 - (-0.04) = 24.90.
    assert updated.measurement_readings[-1].corrected_mm == pytest.approx(24.90)


def test_duplicate_trial_number_is_rejected():
    actor = _student()
    group = _group(actor)
    uow = _uow(actor, group)
    service = MeasurementExperimentService(uow)
    experiment = _create_vernier(service, actor, group)
    uow.experiments.get_by_id_for_update.return_value = experiment

    first = service.add_reading(
        experiment.experiment_id, actor,
        main_scale_reading_mm=10.0, scale_division=5, trial_number=1,
    )
    uow.experiments.get_by_id_for_update.return_value = first

    with pytest.raises(ConflictError, match="already exists"):
        service.add_reading(
            experiment.experiment_id, actor,
            main_scale_reading_mm=11.0, scale_division=6, trial_number=1,
        )


def test_invalid_scale_division_is_rejected():
    actor = _student()
    group = _group(actor)
    uow = _uow(actor, group)
    service = MeasurementExperimentService(uow)
    experiment = _create_vernier(service, actor, group)
    uow.experiments.get_by_id_for_update.return_value = experiment

    with pytest.raises(MeasurementError):
        service.add_reading(
            experiment.experiment_id, actor,
            main_scale_reading_mm=10.0, scale_division=50,
        )


def test_submit_requires_prediction_and_reading():
    actor = _student()
    group = _group(actor)
    uow = _uow(actor, group)
    service = MeasurementExperimentService(uow)
    experiment = _create_vernier(service, actor, group)
    uow.experiments.get_by_id_for_update.return_value = experiment

    with pytest.raises(ConflictError, match="prediction"):
        service.submit_experiment(
            experiment.experiment_id, actor, reason=None,
        )


def test_submit_completes_with_full_evidence():
    actor = _student()
    group = _group(actor)
    uow = _uow(actor, group)
    service = MeasurementExperimentService(uow)
    experiment = _create_vernier(service, actor, group)
    uow.experiments.get_by_id_for_update.return_value = experiment

    experiment = service.save_prediction(
        experiment.experiment_id, actor,
        predicted_value_mm=20.0, explanation="About 20 mm.", confidence=0.6,
    )
    uow.experiments.get_by_id_for_update.return_value = experiment
    experiment = service.add_reading(
        experiment.experiment_id, actor,
        main_scale_reading_mm=19.9, scale_division=6,
    )
    uow.experiments.get_by_id_for_update.return_value = experiment

    submitted = service.submit_experiment(
        experiment.experiment_id, actor, reason=None,
    )

    assert submitted.status is ExperimentStatus.SUBMITTED


def test_compute_results_uses_repeated_readings():
    actor = _student()
    group = _group(actor)
    uow = _uow(actor, group)
    service = MeasurementExperimentService(uow)
    experiment = _create_vernier(service, actor, group)

    # Record three readings of the same specimen.
    for main, division in ((20.0, 0), (20.0, 1), (20.0, 0)):
        uow.experiments.get_by_id_for_update.return_value = experiment
        uow.experiments.get_by_id.return_value = experiment
        experiment = service.add_reading(
            experiment.experiment_id, actor,
            main_scale_reading_mm=main, scale_division=division,
        )

    uow.experiments.get_by_id.return_value = experiment
    results = service.compute_results(experiment.experiment_id, actor)

    assert results["number_of_readings"] == 3
    assert results["mean_corrected_mm"] == pytest.approx(20.006666, abs=1e-5)
    assert results["least_count_mm"] == 0.02
    assert results["standard_deviation_mm"] is not None


def test_measurement_service_rejects_pendulum_experiment():
    actor = _student()
    group = _group(actor)
    uow = _uow(actor, group)
    service = MeasurementExperimentService(uow)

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
        service.add_reading(
            pendulum.experiment_id, actor,
            main_scale_reading_mm=10.0, scale_division=1,
        )
