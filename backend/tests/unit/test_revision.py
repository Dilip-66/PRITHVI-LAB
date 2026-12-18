from dataclasses import FrozenInstanceError, replace
from datetime import datetime, timedelta, timezone
from uuid import UUID, uuid4

import pytest

from app.models.experiment import (
    Experiment,
    ExperimentStatus,
    PendulumConfiguration,
    PredictionEvidence,
    SimulationProvenance,
    TheoryProvenance,
    TrialEvidence,
)
from app.services.revision import create_experiment_revision


NOW = datetime(2030, 1, 1, 12, 0, tzinfo=timezone.utc)
LATER = NOW + timedelta(minutes=10)


def make_experiment(**overrides):
    configuration = PendulumConfiguration(length_m=0.5)
    values = {
        "experiment_id": uuid4(),
        "group_id": uuid4(),
        "title": "Simple Pendulum",
        "configuration": configuration,
        "created_at": NOW,
        "updated_at": NOW,
        "prediction": PredictionEvidence(
            submitted_at=NOW,
            predicted_period_s=1.42,
            explanation="Longer length means longer period.",
            confidence=0.7,
        ),
        "simulation": SimulationProvenance(
            configuration=configuration,
            simulated_period_s=1.43,
            simulation_version="sim-1.0",
            created_at=NOW,
            observations=(1.42, 1.44),
        ),
        "theory": TheoryProvenance(
            configuration=configuration,
            theoretical_period_s=1.41,
            model_name="simple-pendulum",
            model_version="1.0",
            created_at=NOW,
            assumptions=("Small-angle approximation applies.",),
        ),
        "trials": (
            TrialEvidence(
                trial_number=1,
                entered_length=0.5,
                length_unit="m",
                entered_time=14.2,
                time_unit="s",
                oscillations_count=10,
                created_at=NOW,
            ),
        ),
        "explanation": "Original explanation.",
    }
    values.update(overrides)
    return Experiment(**values)


def test_revision_creation_fields():
    experiment = make_experiment()
    actor_id = uuid4()

    revision = create_experiment_revision(
        experiment,
        actor_id,
        "  Corrected explanation  ",
        LATER,
    )

    assert isinstance(revision.revision_id, UUID)
    assert revision.experiment_id == experiment.experiment_id
    assert revision.revision_number == experiment.revision_number + 1
    assert revision.created_by_actor_id == actor_id
    assert revision.reason == "Corrected explanation"
    assert revision.created_at == LATER


def test_revision_snapshot_preserves_all_evidence():
    experiment = make_experiment()
    revision = create_experiment_revision(
        experiment, uuid4(), "Snapshot", LATER
    )
    snapshot = revision.snapshot

    assert snapshot.title == experiment.title
    assert snapshot.configuration == experiment.configuration
    assert snapshot.prediction == experiment.prediction
    assert snapshot.simulation == experiment.simulation
    assert snapshot.theory == experiment.theory
    assert snapshot.trials == experiment.trials
    assert snapshot.explanation == experiment.explanation


def test_original_experiment_is_not_mutated():
    experiment = make_experiment()
    original_revision_number = experiment.revision_number

    create_experiment_revision(
        experiment, uuid4(), "Snapshot", LATER
    )

    assert experiment.revision_number == original_revision_number
    assert experiment.updated_at == NOW
    assert experiment.explanation == "Original explanation."


def test_multiple_historical_revisions():
    experiment = make_experiment()

    first = create_experiment_revision(
        experiment, uuid4(), "First revision", NOW
    )
    persisted = replace(
        experiment,
        revision_number=first.revision_number,
        updated_at=NOW + timedelta(minutes=1),
    )
    second = create_experiment_revision(
        persisted, uuid4(), "Second revision", LATER
    )

    assert first.revision_number == 2
    assert second.revision_number == 3
    assert first.snapshot.explanation == "Original explanation."
    assert second.snapshot.explanation == "Original explanation."
    assert first.revision_id != second.revision_id


def test_revision_references_original_experiment():
    experiment = make_experiment()

    revision = create_experiment_revision(
        experiment, uuid4(), "Evidence correction", LATER
    )

    assert revision.experiment_id == experiment.experiment_id
    assert revision.snapshot.trials[0] == experiment.trials[0]


@pytest.mark.parametrize("value", [None, "not-a-uuid", 123, True])
def test_invalid_actor_id_is_rejected(value):
    with pytest.raises(ValueError, match="created_by_actor_id"):
        create_experiment_revision(
            make_experiment(), value, "Reason", LATER
        )


@pytest.mark.parametrize("value", ["", "   ", None, 123])
def test_empty_or_invalid_reason_is_rejected(value):
    with pytest.raises(ValueError, match="reason"):
        create_experiment_revision(
            make_experiment(), uuid4(), value, LATER
        )


def test_naive_created_at_is_rejected():
    with pytest.raises(ValueError, match="created_at"):
        create_experiment_revision(
            make_experiment(),
            uuid4(),
            "Reason",
            datetime(2030, 1, 1, 12, 0),
        )


def test_revision_rejects_non_experiment_input():
    with pytest.raises(ValueError, match="Experiment"):
        create_experiment_revision(
            "not-an-experiment", uuid4(), "Reason", LATER
        )


def test_revision_and_snapshot_cannot_be_mutated():
    revision = create_experiment_revision(
        make_experiment(), uuid4(), "Reason", LATER
    )

    with pytest.raises(FrozenInstanceError):
        revision.reason = "Changed"

    with pytest.raises(FrozenInstanceError):
        revision.snapshot.title = "Changed"

    with pytest.raises(FrozenInstanceError):
        revision.snapshot.prediction.confidence = 0.1

    with pytest.raises(FrozenInstanceError):
        revision.snapshot.trials[0].entered_time = 99.0
