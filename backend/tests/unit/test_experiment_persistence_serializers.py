
import json
from datetime import datetime, timedelta, timezone
from uuid import uuid4

from app.models.experiment import (
    Experiment,
    ExperimentEvidenceSnapshot,
    ExperimentRevision,
    ExperimentStatus,
    PendulumConfiguration,
    PredictionEvidence,
    SimulationProvenance,
    TheoryProvenance,
    TrialEvidence,
    TrialStatus,
)
from app.models.review import ReviewDecision, TeacherReview
from app.persistence.experiment_serializers import (
    configuration_to_record,
    configuration_from_record,
    prediction_to_record,
    prediction_from_record,
    simulation_to_record,
    simulation_from_record,
    theory_to_record,
    theory_from_record,
    trial_to_record,
    trial_from_record,
    snapshot_to_record,
    snapshot_from_record,
    experiment_to_record,
    experiment_from_record,
    revision_to_record,
    revision_from_record,
    review_to_record,
    review_from_record,
)


NOW = datetime(2026, 11, 16, 12, 0, tzinfo=timezone.utc)


def make_configuration():
    return PendulumConfiguration(
        length_m=1.25,
        gravity_m_s2=9.81,
        release_angle_deg=10.0,
    )


def make_prediction():
    return PredictionEvidence(
        submitted_at=NOW,
        predicted_period_s=2.24,
        explanation="The pendulum should complete one cycle.",
        confidence=0.85,
    )


def make_simulation():
    return SimulationProvenance(
        configuration=make_configuration(),
        simulated_period_s=2.25,
        simulation_version="1.0.0",
        created_at=NOW,
        observations=(2.24, 2.25, 2.26),
    )


def make_theory():
    return TheoryProvenance(
        configuration=make_configuration(),
        theoretical_period_s=2.245,
        model_name="Simple Pendulum Model",
        model_version="1.0.0",
        created_at=NOW,
        assumptions=(
            "Small-angle approximation",
            "Negligible air resistance",
        ),
    )


def make_trial():
    return TrialEvidence(
        trial_number=1,
        entered_length=125.0,
        length_unit="cm",
        entered_time=22.5,
        time_unit="s",
        oscillations_count=10,
        created_at=NOW,
        calculated_period_s=2.25,
        status=TrialStatus.VALID,
        has_issue=False,
        issue_note=None,
    )


def make_snapshot():
    return ExperimentEvidenceSnapshot(
        title="Pendulum Investigation",
        configuration=make_configuration(),
        prediction=make_prediction(),
        simulation=make_simulation(),
        theory=make_theory(),
        trials=(make_trial(),),
        explanation="Investigating the relationship between length and period.",
    )


def make_experiment():
    return Experiment(
        experiment_id=uuid4(),
        group_id=uuid4(),
        title="Pendulum Investigation",
        configuration=make_configuration(),
        created_at=NOW,
        updated_at=NOW + timedelta(minutes=5),
        prediction=make_prediction(),
        simulation=make_simulation(),
        theory=make_theory(),
        trials=(make_trial(),),
        explanation="Initial investigation.",
        status=ExperimentStatus.IN_PROGRESS,
        revision_number=2,
    )


def test_configuration_round_trip():
    configuration = make_configuration()

    restored = configuration_from_record(
        configuration_to_record(configuration)
    )

    assert restored == configuration


def test_prediction_round_trip():
    prediction = make_prediction()

    restored = prediction_from_record(
        prediction_to_record(prediction)
    )

    assert restored == prediction


def test_optional_prediction_round_trip():
    assert prediction_to_record(None) is None
    assert prediction_from_record(None) is None


def test_simulation_round_trip():
    simulation = make_simulation()

    restored = simulation_from_record(
        simulation_to_record(simulation)
    )

    assert restored == simulation


def test_theory_round_trip():
    theory = make_theory()

    restored = theory_from_record(
        theory_to_record(theory)
    )

    assert restored == theory


def test_trial_round_trip():
    trial = make_trial()

    restored = trial_from_record(
        trial_to_record(trial)
    )

    assert restored == trial


def test_snapshot_round_trip():
    snapshot = make_snapshot()

    record = snapshot_to_record(snapshot)

    # Snapshot is stored as JSONB: it must be JSON serializable.
    json.dumps(record)

    restored = snapshot_from_record(record)

    assert restored == snapshot


def test_experiment_round_trip():
    experiment = make_experiment()

    record = experiment_to_record(experiment)

    # Only JSONB columns are JSON encoded.
    json.dumps(record["configuration"])
    json.dumps(record["prediction"])
    json.dumps(record["simulation"])
    json.dumps(record["theory"])
    json.dumps(record["trials"])

    restored = experiment_from_record(record)

    assert restored == experiment


def test_experiment_with_optional_evidence_round_trip():
    experiment = Experiment(
        experiment_id=uuid4(),
        group_id=uuid4(),
        title="Basic Pendulum Test",
        configuration=make_configuration(),
        created_at=NOW,
        updated_at=NOW,
    )

    restored = experiment_from_record(
        experiment_to_record(experiment)
    )

    assert restored == experiment


def test_revision_round_trip():
    revision = ExperimentRevision(
        revision_id=uuid4(),
        experiment_id=uuid4(),
        revision_number=2,
        snapshot=make_snapshot(),
        created_by_actor_id=uuid4(),
        reason="Corrected the recorded experimental explanation.",
        created_at=NOW,
    )

    record = revision_to_record(revision)

    json.dumps(record["snapshot"])

    restored = revision_from_record(record)

    assert restored == revision


def test_teacher_review_round_trip():
    review = TeacherReview(
        review_id=uuid4(),
        experiment_id=uuid4(),
        reviewer_actor_id=uuid4(),
        decision=ReviewDecision.NEEDS_REVISION,
        feedback="Please repeat the third physical trial.",
        created_at=NOW,
    )

    restored = review_from_record(
        review_to_record(review)
    )

    assert restored == review


def test_optional_simulation_and_theory_round_trip():
    assert simulation_to_record(None) is None
    assert simulation_from_record(None) is None

    assert theory_to_record(None) is None
    assert theory_from_record(None) is None
