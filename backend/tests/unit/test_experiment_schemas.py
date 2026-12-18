
from datetime import datetime, timedelta, timezone
from uuid import uuid4

import pytest
from pydantic import ValidationError

from app.schemas.experiment import (
    ExperimentCreateRequest,
    ExperimentRecord,
    ExperimentStatus,
    PendulumConfiguration,
    PredictionSubmission,
    TrialMeasurement,
)


def test_pendulum_configuration_defaults():
    configuration = PendulumConfiguration(length_m=0.5)

    assert configuration.length_m == pytest.approx(0.5)
    assert configuration.gravity_m_s2 == pytest.approx(9.81)
    assert configuration.release_angle_deg == pytest.approx(10.0)


@pytest.mark.parametrize(
    "value",
    [0, -1, float("inf"), float("-inf"), float("nan"), True, "0.5", None],
)
def test_invalid_pendulum_length_is_rejected(value):
    with pytest.raises(ValidationError):
        PendulumConfiguration(length_m=value)


@pytest.mark.parametrize(
    "value",
    [0, -9.81, float("inf"), float("nan"), True, "9.81"],
)
def test_invalid_gravity_is_rejected(value):
    with pytest.raises(ValidationError):
        PendulumConfiguration(length_m=0.5, gravity_m_s2=value)


@pytest.mark.parametrize(
    "value",
    [0, -1, 91, float("inf"), float("nan"), True, "10"],
)
def test_invalid_release_angle_is_rejected(value):
    with pytest.raises(ValidationError):
        PendulumConfiguration(length_m=0.5, release_angle_deg=value)


def test_prediction_accepts_numeric_prediction():
    prediction = PredictionSubmission(predicted_period_s=1.42)

    assert prediction.predicted_period_s == pytest.approx(1.42)
    assert prediction.reasoning is None


def test_prediction_accepts_reasoning_without_numeric_prediction():
    prediction = PredictionSubmission(
        reasoning="Increasing the length should increase the period."
    )

    assert prediction.predicted_period_s is None
    assert prediction.reasoning.startswith("Increasing")


def test_prediction_accepts_both_fields():
    prediction = PredictionSubmission(
        predicted_period_s=1.42,
        reasoning="A longer pendulum should have a longer period.",
    )

    assert prediction.predicted_period_s == pytest.approx(1.42)
    assert prediction.reasoning is not None


def test_prediction_rejects_empty_submission():
    with pytest.raises(ValidationError):
        PredictionSubmission()


def test_prediction_rejects_whitespace_reasoning():
    with pytest.raises(ValidationError):
        PredictionSubmission(reasoning="   ")


def test_prediction_rejects_invalid_numeric_value():
    with pytest.raises(ValidationError):
        PredictionSubmission(predicted_period_s=True)


def test_trial_measurement_preserves_raw_observation():
    trial = TrialMeasurement(
        trial_number=1,
        oscillations_count=10,
        measured_time_s=20.35,
    )

    assert trial.trial_number == 1
    assert trial.oscillations_count == 10
    assert trial.measured_time_s == pytest.approx(20.35)


@pytest.mark.parametrize(
    "payload",
    [
        {
            "trial_number": 0,
            "oscillations_count": 10,
            "measured_time_s": 20.0,
        },
        {
            "trial_number": 1,
            "oscillations_count": 0,
            "measured_time_s": 20.0,
        },
        {
            "trial_number": 1,
            "oscillations_count": 10,
            "measured_time_s": 0,
        },
        {
            "trial_number": True,
            "oscillations_count": 10,
            "measured_time_s": 20.0,
        },
        {
            "trial_number": 1,
            "oscillations_count": True,
            "measured_time_s": 20.0,
        },
        {
            "trial_number": 1,
            "oscillations_count": 10,
            "measured_time_s": float("nan"),
        },
    ],
)
def test_invalid_trial_measurements_are_rejected(payload):
    with pytest.raises(ValidationError):
        TrialMeasurement(**payload)


def test_experiment_create_request_defaults_and_normalizes():
    request = ExperimentCreateRequest(
        title="  Pendulum Investigation  ",
        group_label="  Group A  ",
        configuration={"length_m": 0.5},
    )

    assert request.title == "Pendulum Investigation"
    assert request.group_label == "Group A"
    assert request.configuration.gravity_m_s2 == pytest.approx(9.81)


def test_experiment_create_rejects_unknown_fields():
    with pytest.raises(ValidationError):
        ExperimentCreateRequest(
            configuration={"length_m": 0.5},
            unexpected_field="not allowed",
        )


def test_experiment_record_accepts_valid_record():
    now = datetime.now(timezone.utc)

    record = ExperimentRecord(
        id=uuid4(),
        title="Simple Pendulum",
        status=ExperimentStatus.IN_PROGRESS,
        configuration={"length_m": 0.5},
        prediction={
            "predicted_period_s": 1.42,
            "reasoning": "A longer pendulum should have a longer period.",
        },
        simulated_period_s=1.43,
        trials=[
            {
                "trial_number": 1,
                "oscillations_count": 10,
                "measured_time_s": 14.3,
            }
        ],
        created_at=now,
        updated_at=now,
    )

    assert record.status == ExperimentStatus.IN_PROGRESS
    assert record.trials[0].measured_time_s == pytest.approx(14.3)
    assert record.simulated_period_s == pytest.approx(1.43)


def test_experiment_record_rejects_duplicate_trial_numbers():
    now = datetime.now(timezone.utc)

    with pytest.raises(ValidationError):
        ExperimentRecord(
            id=uuid4(),
            title="Simple Pendulum",
            status=ExperimentStatus.IN_PROGRESS,
            configuration={"length_m": 0.5},
            trials=[
                {
                    "trial_number": 1,
                    "oscillations_count": 10,
                    "measured_time_s": 20.0,
                },
                {
                    "trial_number": 1,
                    "oscillations_count": 10,
                    "measured_time_s": 20.2,
                },
            ],
            created_at=now,
            updated_at=now,
        )


def test_experiment_record_rejects_naive_timestamps():
    now = datetime.now()

    with pytest.raises(ValidationError):
        ExperimentRecord(
            id=uuid4(),
            title="Simple Pendulum",
            status=ExperimentStatus.DRAFT,
            configuration={"length_m": 0.5},
            created_at=now,
            updated_at=now,
        )


def test_experiment_record_rejects_updated_timestamp_before_created():
    now = datetime.now(timezone.utc)

    with pytest.raises(ValidationError):
        ExperimentRecord(
            id=uuid4(),
            title="Simple Pendulum",
            status=ExperimentStatus.DRAFT,
            configuration={"length_m": 0.5},
            created_at=now,
            updated_at=now - timedelta(seconds=1),
        )
