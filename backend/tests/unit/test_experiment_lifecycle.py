from datetime import datetime, timedelta, timezone
from uuid import uuid4

import pytest

from app.core.domain_errors import InvalidStateTransitionError
from app.models.experiment import (
    Experiment,
    ExperimentStatus,
    PendulumConfiguration,
    PredictionEvidence,
    TrialEvidence,
)
from app.services.experiment_lifecycle import transition_experiment


NOW = datetime(2030, 1, 1, 12, 0, tzinfo=timezone.utc)
LATER = NOW + timedelta(minutes=5)


def make_experiment(status=ExperimentStatus.DRAFT, **overrides):
    values = {
        "experiment_id": uuid4(),
        "group_id": uuid4(),
        "title": "Simple Pendulum",
        "configuration": PendulumConfiguration(length_m=0.5),
        "created_at": NOW,
        "updated_at": NOW,
        "status": status,
    }
    values.update(overrides)
    return Experiment(**values)


@pytest.mark.parametrize(
    ("start_status", "target_status"),
    [
        (ExperimentStatus.DRAFT, ExperimentStatus.IN_PROGRESS),
        (ExperimentStatus.IN_PROGRESS, ExperimentStatus.SUBMITTED),
        (ExperimentStatus.SUBMITTED, ExperimentStatus.REVIEWED),
        (ExperimentStatus.SUBMITTED, ExperimentStatus.IN_PROGRESS),
    ],
)
def test_permitted_linear_transitions(start_status, target_status):
    experiment = make_experiment(status=start_status)

    updated = transition_experiment(
        experiment, target_status, LATER
    )

    assert updated.status is target_status
    assert updated.updated_at == LATER
    assert updated.experiment_id == experiment.experiment_id


@pytest.mark.parametrize(
    ("start_status", "target_status"),
    [
        (ExperimentStatus.DRAFT, ExperimentStatus.SUBMITTED),
        (ExperimentStatus.DRAFT, ExperimentStatus.REVIEWED),
        (ExperimentStatus.DRAFT, ExperimentStatus.DRAFT),
        (ExperimentStatus.IN_PROGRESS, ExperimentStatus.DRAFT),
        (ExperimentStatus.IN_PROGRESS, ExperimentStatus.REVIEWED),
        (ExperimentStatus.SUBMITTED, ExperimentStatus.DRAFT),
        (ExperimentStatus.REVIEWED, ExperimentStatus.SUBMITTED),
        (ExperimentStatus.REVIEWED, ExperimentStatus.IN_PROGRESS),
        (ExperimentStatus.REVIEWED, ExperimentStatus.DRAFT),
        (ExperimentStatus.REVIEWED, ExperimentStatus.REVIEWED),
    ],
)
def test_disallowed_transitions_are_rejected(
    start_status, target_status
):
    experiment = make_experiment(status=start_status)

    with pytest.raises(InvalidStateTransitionError):
        transition_experiment(experiment, target_status, LATER)


@pytest.mark.parametrize(
    "target_status", ["graded", "draft", "", None, 123]
)
def test_invalid_target_status_is_rejected(target_status):
    experiment = make_experiment()

    with pytest.raises(InvalidStateTransitionError):
        transition_experiment(experiment, target_status, LATER)


def test_naive_datetime_is_rejected():
    experiment = make_experiment()

    with pytest.raises(ValueError, match="now"):
        transition_experiment(
            experiment,
            ExperimentStatus.IN_PROGRESS,
            datetime(2030, 1, 1, 12, 5),
        )


def test_backwards_timestamp_is_rejected():
    experiment = make_experiment()

    with pytest.raises(
        InvalidStateTransitionError, match="backwards"
    ):
        transition_experiment(
            experiment,
            ExperimentStatus.IN_PROGRESS,
            NOW - timedelta(seconds=1),
        )


def test_equal_timestamp_is_allowed():
    experiment = make_experiment()

    updated = transition_experiment(
        experiment, ExperimentStatus.IN_PROGRESS, NOW
    )

    assert updated.updated_at == experiment.updated_at


def test_original_experiment_is_not_mutated():
    experiment = make_experiment()

    transition_experiment(
        experiment, ExperimentStatus.IN_PROGRESS, LATER
    )

    assert experiment.status is ExperimentStatus.DRAFT
    assert experiment.updated_at == NOW


def test_evidence_is_preserved_across_transition():
    prediction = PredictionEvidence(
        submitted_at=NOW, predicted_period_s=1.42
    )
    trial = TrialEvidence(
        trial_number=1,
        entered_length=0.5,
        length_unit="m",
        entered_time=14.2,
        time_unit="s",
        oscillations_count=10,
        created_at=NOW,
    )
    experiment = make_experiment(
        prediction=prediction,
        trials=(trial,),
        explanation="Preserved explanation.",
    )

    updated = transition_experiment(
        experiment, ExperimentStatus.IN_PROGRESS, LATER
    )

    assert updated.prediction is prediction
    assert updated.trials == experiment.trials
    assert updated.explanation == "Preserved explanation."


def test_transition_rejects_non_experiment_input():
    with pytest.raises(ValueError, match="Experiment"):
        transition_experiment(
            "not-an-experiment",
            ExperimentStatus.IN_PROGRESS,
            LATER,
        )
