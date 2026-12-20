"""API and cross-module integration tests for measurement experiments.

All persistence is mocked; no database or student record is touched.
"""

from datetime import datetime, timezone
from unittest.mock import MagicMock
from uuid import uuid4

import pytest
from fastapi import HTTPException

from app.api.v1.experiments import (
    create_measurement_experiment,
    submit_experiment,
)
from app.models.classroom import GroupStatus
from app.models.experiment import (
    Experiment,
    ExperimentStatus,
    MeasurementConfiguration,
    MeasurementInstrument,
    MeasurementPrediction,
    MeasurementReading,
)
from app.models.identity import Actor, ActorStatus, ActorType
from app.schemas.measurement_experiment import (
    MeasurementConfigurationRequest,
    MeasurementCreateRequest,
)
from app.services.student_portal_application import _attempt_summary
from app.services.teacher_review_application import (
    _measurement_results,
    _measurement_view,
)
from app.services.group_attempt_application import GroupAttemptApplicationService
from app.models.investigation import InvestigationStatus

NOW = datetime(2026, 12, 20, 10, 0, tzinfo=timezone.utc)


def _student() -> Actor:
    return Actor(
        actor_id=uuid4(),
        actor_type=ActorType.STUDENT,
        display_name="Asha",
        status=ActorStatus.ACTIVE,
        user_id=None,
    )


def _uow(actor: Actor, *, member: bool = True) -> MagicMock:
    group = MagicMock()
    group.group_id = uuid4()
    group.status = GroupStatus.ACTIVE
    group.accepts_new_members.return_value = True

    membership = MagicMock()
    membership.is_active = True
    membership.group_id = group.group_id
    membership.actor_id = actor.actor_id

    uow = MagicMock()
    uow.groups.get_by_id_for_update.return_value = group
    uow.groups.get_by_id.return_value = group
    uow.groups.get_membership.return_value = membership if member else None
    return uow


def _create_body() -> MeasurementCreateRequest:
    return MeasurementCreateRequest(
        title="Vernier Investigation",
        configuration=MeasurementConfigurationRequest(
            instrument="vernier_caliper",
            zero_error_mm=0.04,
            main_scale_division_mm=1.0,
            vernier_divisions=50,
        ),
    )


def _measurement_experiment(
    *,
    prediction: bool = True,
    readings: int = 2,
    explanation: str | None = "Mean corrected reading was 20.02 mm.",
) -> Experiment:
    configuration = MeasurementConfiguration(
        instrument=MeasurementInstrument.VERNIER_CALIPER,
        zero_error_mm=0.04,
    )
    return Experiment(
        experiment_id=uuid4(),
        group_id=uuid4(),
        title="Vernier Investigation",
        configuration=None,
        created_at=NOW,
        updated_at=NOW,
        status=ExperimentStatus.IN_PROGRESS,
        revision_number=1 + readings + (1 if prediction else 0),
        experiment_type="vernier-caliper",
        measurement_configuration=configuration,
        measurement_prediction=(
            MeasurementPrediction(
                submitted_at=NOW, predicted_value_mm=20.0
            )
            if prediction
            else None
        ),
        measurement_readings=tuple(
            MeasurementReading(
                trial_number=index + 1,
                main_scale_reading_mm=20.0,
                scale_division=index,
                observed_mm=20.0 + index * 0.02,
                zero_error_mm=0.04,
                corrected_mm=19.96 + index * 0.02,
                created_at=NOW,
            )
            for index in range(readings)
        ),
        explanation=explanation,
    )


# ------------------------------------------------------------------ #
# API routes
# ------------------------------------------------------------------ #


def test_create_measurement_endpoint_returns_measurement_view():
    actor = _student()
    uow = _uow(actor)

    result = create_measurement_experiment(
        uow.groups.get_by_id_for_update.return_value.group_id,
        _create_body(),
        actor=actor,
        unit_of_work=uow,
    )

    assert result.experiment_type == "vernier-caliper"
    assert result.configuration.instrument == "vernier_caliper"
    assert result.configuration.least_count_mm == 0.02
    assert result.configuration.zero_correction_mm == pytest.approx(-0.04)
    uow.experiments.save.assert_called_once()


def test_create_measurement_requires_group_membership():
    actor = _student()
    uow = _uow(actor, member=False)

    with pytest.raises(HTTPException) as exc:
        create_measurement_experiment(
            uow.groups.get_by_id_for_update.return_value.group_id,
            _create_body(),
            actor=actor,
            unit_of_work=uow,
        )

    assert exc.value.status_code == 403


def test_submit_route_dispatches_measurement_experiments():
    actor = _student()
    uow = _uow(actor)
    experiment = _measurement_experiment()
    uow.experiments.get_by_id.return_value = experiment
    uow.experiments.get_by_id_for_update.return_value = experiment

    result = submit_experiment(
        experiment.experiment_id,
        body=None,
        actor=actor,
        unit_of_work=uow,
    )

    assert result.status == "submitted"
    uow.experiment_revisions.save_revision.assert_called_once()


def test_submit_route_rejects_incomplete_measurement():
    actor = _student()
    uow = _uow(actor)
    experiment = _measurement_experiment(prediction=False, readings=0, explanation=None)
    uow.experiments.get_by_id.return_value = experiment
    uow.experiments.get_by_id_for_update.return_value = experiment

    with pytest.raises(HTTPException) as exc:
        submit_experiment(
            experiment.experiment_id,
            body=None,
            actor=actor,
            unit_of_work=uow,
        )

    assert exc.value.status_code == 409


# ------------------------------------------------------------------ #
# Teacher review + student history
# ------------------------------------------------------------------ #


def test_review_view_shows_raw_and_corrected_measurements():
    experiment = _measurement_experiment()

    view = _measurement_view(experiment)

    assert view is not None
    assert view["configuration"]["least_count_mm"] == 0.02
    assert view["configuration"]["zero_correction_mm"] == pytest.approx(-0.04)
    first = view["readings"][0]
    assert first["main_scale_reading_mm"] == 20.0
    assert first["corrected_mm"] == pytest.approx(19.96)


def test_review_results_summarise_measurements():
    experiment = _measurement_experiment()

    results = _measurement_results(experiment)

    assert results is not None
    assert results["number_of_readings"] == 2
    assert results["mean_corrected_mm"] == pytest.approx(19.97)
    assert results["predicted_value_mm"] == 20.0


def test_student_history_summary_uses_measurement_evidence():
    experiment = _measurement_experiment()

    summary = _attempt_summary(experiment, review=None)

    assert summary["status"] == "in_progress"
    assert summary["progress_percent"] == 90


# ------------------------------------------------------------------ #
# Experiment association
# ------------------------------------------------------------------ #


def _attempt_uow(actor: Actor, experiment_key: str) -> MagicMock:
    group = MagicMock()
    group.group_id = uuid4()
    group.session_id = uuid4()
    group.status = GroupStatus.ACTIVE
    group.accepts_new_members.return_value = True

    session = MagicMock()
    session.session_id = group.session_id
    session.classroom_id = None
    session.owner_actor_id = uuid4()
    session.experiment_key = experiment_key
    session.status = InvestigationStatus.ACTIVE

    membership = MagicMock()
    membership.is_active = True
    membership.group_id = group.group_id
    membership.actor_id = actor.actor_id

    uow = MagicMock()
    uow.groups.get_by_id.return_value = group
    uow.groups.get_by_id_for_update.return_value = group
    uow.groups.get_membership.return_value = membership
    uow.investigation.get_investigation_session.return_value = session
    uow.investigation.get_latest_experiment_by_group.return_value = None
    uow.investigation.get_runner_actor_id.return_value = actor.actor_id
    return uow


def _saved_experiment(uow: MagicMock) -> Experiment:
    return uow.experiments.save.call_args.args[0]


def test_vernier_session_creates_vernier_attempt():
    actor = _student()
    uow = _attempt_uow(actor, "vernier-micrometer")

    GroupAttemptApplicationService(uow).create_or_get(
        actor,
        group_id=uow.groups.get_by_id.return_value.group_id,
        title="Vernier Investigation",
        length_m=1.0,
        gravity_m_s2=9.81,
        release_angle_deg=10.0,
    )

    experiment = _saved_experiment(uow)
    assert experiment.experiment_type == "vernier-caliper"
    assert experiment.measurement_configuration.instrument.value == "vernier_caliper"


def test_micrometer_session_creates_micrometer_attempt():
    actor = _student()
    uow = _attempt_uow(actor, "micrometer")

    GroupAttemptApplicationService(uow).create_or_get(
        actor,
        group_id=uow.groups.get_by_id.return_value.group_id,
        title="Micrometer Investigation",
        length_m=1.0,
        gravity_m_s2=9.81,
        release_angle_deg=10.0,
    )

    experiment = _saved_experiment(uow)
    assert experiment.experiment_type == "micrometer"
    assert experiment.measurement_configuration.instrument.value == "micrometer"


def test_pendulum_session_still_creates_pendulum_attempt():
    actor = _student()
    uow = _attempt_uow(actor, "simple-pendulum")

    GroupAttemptApplicationService(uow).create_or_get(
        actor,
        group_id=uow.groups.get_by_id.return_value.group_id,
        title="Pendulum Investigation",
        length_m=1.0,
        gravity_m_s2=9.81,
        release_angle_deg=10.0,
    )

    experiment = _saved_experiment(uow)
    assert experiment.experiment_type == "simple-pendulum"
    assert experiment.configuration.length_m == 1.0
    assert experiment.measurement_configuration is None
