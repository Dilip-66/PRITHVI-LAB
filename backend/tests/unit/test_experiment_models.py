from dataclasses import FrozenInstanceError
from datetime import datetime, timedelta, timezone
from uuid import uuid4

import pytest

from app.models.experiment import (
    Experiment,
    ExperimentEvidenceSnapshot,
    ExperimentStatus,
    PendulumConfiguration,
    PredictionEvidence,
    SimulationProvenance,
    TheoryProvenance,
    TrialEvidence,
    TrialStatus,
)


NOW = datetime(2030, 1, 1, 12, 0, tzinfo=timezone.utc)


def make_configuration(**overrides):
    values = {"length_m": 0.5}
    values.update(overrides)
    return PendulumConfiguration(**values)


def make_prediction(**overrides):
    values = {
        "submitted_at": NOW,
        "predicted_period_s": 1.42,
    }
    values.update(overrides)
    return PredictionEvidence(**values)


def make_simulation(**overrides):
    values = {
        "configuration": make_configuration(),
        "simulated_period_s": 1.43,
        "simulation_version": "sim-1.0",
        "created_at": NOW,
    }
    values.update(overrides)
    return SimulationProvenance(**values)


def make_theory(**overrides):
    values = {
        "configuration": make_configuration(),
        "theoretical_period_s": 1.41,
        "model_name": "simple-pendulum",
        "model_version": "1.0",
        "created_at": NOW,
    }
    values.update(overrides)
    return TheoryProvenance(**values)


def make_trial(**overrides):
    values = {
        "trial_number": 1,
        "entered_length": 0.5,
        "length_unit": "m",
        "entered_time": 14.2,
        "time_unit": "s",
        "oscillations_count": 10,
        "created_at": NOW,
    }
    values.update(overrides)
    return TrialEvidence(**values)


def make_experiment(**overrides):
    values = {
        "experiment_id": uuid4(),
        "group_id": uuid4(),
        "title": "Simple Pendulum",
        "configuration": make_configuration(),
        "created_at": NOW,
        "updated_at": NOW + timedelta(minutes=5),
    }
    values.update(overrides)
    return Experiment(**values)


class TestPendulumConfiguration:
    def test_valid_configuration_and_defaults(self):
        configuration = PendulumConfiguration(length_m=0.5)

        assert configuration.length_m == pytest.approx(0.5)
        assert configuration.gravity_m_s2 == pytest.approx(9.81)
        assert configuration.release_angle_deg == pytest.approx(10.0)

    def test_integer_inputs_are_accepted(self):
        configuration = PendulumConfiguration(
            length_m=1,
            gravity_m_s2=9,
            release_angle_deg=45,
        )

        assert isinstance(configuration.length_m, float)
        assert configuration.length_m == pytest.approx(1.0)
        assert configuration.gravity_m_s2 == pytest.approx(9.0)
        assert configuration.release_angle_deg == pytest.approx(45.0)

    @pytest.mark.parametrize(
        "value",
        [0, -1, float("inf"), float("-inf"), float("nan"), True, "0.5", None],
    )
    def test_invalid_length_is_rejected(self, value):
        with pytest.raises(ValueError, match="length_m"):
            PendulumConfiguration(length_m=value)

    @pytest.mark.parametrize(
        "value",
        [0, -9.81, float("inf"), float("nan"), True, "9.81", None],
    )
    def test_invalid_gravity_is_rejected(self, value):
        with pytest.raises(ValueError, match="gravity_m_s2"):
            PendulumConfiguration(length_m=0.5, gravity_m_s2=value)

    @pytest.mark.parametrize(
        "value",
        [0, -1, 90.0001, float("inf"), float("nan"), True, "10", None],
    )
    def test_invalid_angle_is_rejected(self, value):
        with pytest.raises(ValueError, match="release_angle_deg"):
            PendulumConfiguration(length_m=0.5, release_angle_deg=value)

    def test_ninety_degree_boundary_is_accepted(self):
        configuration = PendulumConfiguration(
            length_m=0.5, release_angle_deg=90
        )

        assert configuration.release_angle_deg == pytest.approx(90.0)

    def test_configuration_is_immutable(self):
        configuration = make_configuration()

        with pytest.raises(FrozenInstanceError):
            configuration.length_m = 2.0


class TestPredictionEvidence:
    def test_prediction_creation(self):
        prediction = make_prediction(
            explanation="Longer length gives a longer period.",
            confidence=0.75,
        )

        assert prediction.predicted_period_s == pytest.approx(1.42)
        assert prediction.explanation.startswith("Longer length")
        assert prediction.confidence == pytest.approx(0.75)
        assert prediction.submitted_at == NOW

    def test_explanation_only_prediction(self):
        prediction = PredictionEvidence(
            submitted_at=NOW,
            explanation="  A longer pendulum should swing more slowly.  ",
        )

        assert prediction.predicted_period_s is None
        assert prediction.explanation.startswith("A longer")

    def test_empty_prediction_is_rejected(self):
        with pytest.raises(ValueError, match="Provide"):
            PredictionEvidence(submitted_at=NOW)

    @pytest.mark.parametrize(
        "value", [0, -1, float("inf"), float("nan"), True, "1.4"]
    )
    def test_invalid_predicted_period_is_rejected(self, value):
        with pytest.raises(ValueError, match="predicted_period_s"):
            make_prediction(predicted_period_s=value)

    @pytest.mark.parametrize(
        "value", [-0.1, 1.1, float("inf"), True, "0.5"]
    )
    def test_invalid_confidence_is_rejected(self, value):
        with pytest.raises(ValueError, match="confidence"):
            make_prediction(confidence=value)

    def test_naive_submitted_at_is_rejected(self):
        with pytest.raises(ValueError, match="submitted_at"):
            PredictionEvidence(
                submitted_at=datetime(2030, 1, 1, 12, 0),
                predicted_period_s=1.42,
            )

    def test_prediction_is_immutable(self):
        prediction = make_prediction()

        with pytest.raises(FrozenInstanceError):
            prediction.confidence = 0.9


class TestSimulationProvenance:
    def test_simulation_creation_and_observations(self):
        simulation = make_simulation(
            observations=[1.42, 1.44, 1.43]
        )

        assert simulation.simulated_period_s == pytest.approx(1.43)
        assert simulation.observations == pytest.approx(
            (1.42, 1.44, 1.43)
        )
        assert simulation.simulation_version == "sim-1.0"

    def test_simulation_requires_configuration_instance(self):
        with pytest.raises(ValueError, match="configuration"):
            make_simulation(configuration={"length_m": 0.5})

    @pytest.mark.parametrize(
        "value", [0, -1, float("inf"), float("nan"), True, "1.4"]
    )
    def test_invalid_simulated_period_is_rejected(self, value):
        with pytest.raises(ValueError, match="simulated_period_s"):
            make_simulation(simulated_period_s=value)

    @pytest.mark.parametrize("value", ["", "   ", None, 123])
    def test_invalid_simulation_version_is_rejected(self, value):
        with pytest.raises(ValueError, match="simulation_version"):
            make_simulation(simulation_version=value)

    def test_naive_created_at_is_rejected(self):
        with pytest.raises(ValueError, match="created_at"):
            make_simulation(created_at=datetime(2030, 1, 1, 12, 0))

    @pytest.mark.parametrize(
        "value", [[1.0, float("nan")], [True], ["1.0"], "1.0"]
    )
    def test_invalid_observations_are_rejected(self, value):
        with pytest.raises(ValueError, match="observations"):
            make_simulation(observations=value)

    def test_simulation_is_immutable(self):
        simulation = make_simulation()

        with pytest.raises(FrozenInstanceError):
            simulation.simulated_period_s = 9.9


class TestTheoryProvenance:
    def test_theory_creation_with_assumptions(self):
        theory = make_theory(
            assumptions=[
                "Small-angle approximation applies.",
                "Air resistance is negligible.",
            ]
        )

        assert theory.theoretical_period_s == pytest.approx(1.41)
        assert len(theory.assumptions) == 2
        assert theory.model_name == "simple-pendulum"

    def test_theory_can_omit_created_at(self):
        theory = TheoryProvenance(
            configuration=make_configuration(),
            theoretical_period_s=1.41,
            model_name="simple-pendulum",
            model_version="1.0",
        )

        assert theory.created_at is None

    def test_theory_requires_configuration_instance(self):
        with pytest.raises(ValueError, match="configuration"):
            make_theory(configuration="configuration")

    @pytest.mark.parametrize(
        "value", [0, -1, float("inf"), float("nan"), True, "1.4"]
    )
    def test_invalid_theoretical_period_is_rejected(self, value):
        with pytest.raises(ValueError, match="theoretical_period_s"):
            make_theory(theoretical_period_s=value)

    @pytest.mark.parametrize(
        "field", ["model_name", "model_version"]
    )
    @pytest.mark.parametrize("value", ["", "   ", None, 123])
    def test_invalid_model_fields_are_rejected(self, field, value):
        with pytest.raises(ValueError, match=field):
            make_theory(**{field: value})

    def test_naive_created_at_is_rejected(self):
        with pytest.raises(ValueError, match="created_at"):
            make_theory(created_at=datetime(2030, 1, 1, 12, 0))

    @pytest.mark.parametrize(
        "value", [[""], ["  "], [123], ["valid", 5]]
    )
    def test_invalid_assumptions_are_rejected(self, value):
        with pytest.raises(ValueError, match="assumptions"):
            make_theory(assumptions=value)

    def test_theory_is_immutable(self):
        theory = make_theory()

        with pytest.raises(FrozenInstanceError):
            theory.model_version = "2.0"


class TestTrialEvidence:
    def test_physical_trial_creation_preserves_raw_inputs(self):
        trial = make_trial(calculated_period_s=1.42)

        assert trial.trial_number == 1
        assert trial.entered_length == pytest.approx(0.5)
        assert trial.length_unit == "m"
        assert trial.entered_time == pytest.approx(14.2)
        assert trial.time_unit == "s"
        assert trial.oscillations_count == 10
        assert trial.calculated_period_s == pytest.approx(1.42)
        assert trial.status is TrialStatus.VALID
        assert trial.has_issue is False

    def test_failed_trial_is_preserved_with_issue(self):
        trial = make_trial(
            status=TrialStatus.FAILED,
            has_issue=True,
            issue_note="Timing started late.",
            calculated_period_s=None,
        )

        assert trial.status is TrialStatus.FAILED
        assert trial.has_issue is True
        assert trial.issue_note == "Timing started late."
        assert trial.calculated_period_s is None

    @pytest.mark.parametrize("status", list(TrialStatus))
    def test_all_trial_statuses_are_accepted(self, status):
        trial = make_trial(status=status)

        assert trial.status is status

    @pytest.mark.parametrize("value", [0, -1, True, 1.5, "1", None])
    def test_invalid_trial_number_is_rejected(self, value):
        with pytest.raises(ValueError, match="trial_number"):
            make_trial(trial_number=value)

    @pytest.mark.parametrize(
        "value", [0, -1, float("inf"), float("nan"), True, "0.5"]
    )
    def test_invalid_entered_length_is_rejected(self, value):
        with pytest.raises(ValueError, match="entered_length"):
            make_trial(entered_length=value)

    @pytest.mark.parametrize("value", ["", "   ", None, 1])
    def test_invalid_length_unit_is_rejected(self, value):
        with pytest.raises(ValueError, match="length_unit"):
            make_trial(length_unit=value)

    @pytest.mark.parametrize(
        "value", [0, -1, float("inf"), float("nan"), True, "14.2"]
    )
    def test_invalid_entered_time_is_rejected(self, value):
        with pytest.raises(ValueError, match="entered_time"):
            make_trial(entered_time=value)

    @pytest.mark.parametrize("value", ["", "   ", None, 1])
    def test_invalid_time_unit_is_rejected(self, value):
        with pytest.raises(ValueError, match="time_unit"):
            make_trial(time_unit=value)

    @pytest.mark.parametrize("value", [0, -1, True, 2.5, "10"])
    def test_invalid_oscillations_count_is_rejected(self, value):
        with pytest.raises(ValueError, match="oscillations_count"):
            make_trial(oscillations_count=value)

    @pytest.mark.parametrize(
        "value", [0, -1, float("inf"), float("nan"), True, "1.4"]
    )
    def test_invalid_calculated_period_is_rejected(self, value):
        with pytest.raises(ValueError, match="calculated_period_s"):
            make_trial(calculated_period_s=value)

    def test_invalid_trial_status_is_rejected(self):
        with pytest.raises(ValueError, match="status"):
            make_trial(status="accepted")

    @pytest.mark.parametrize("value", [1, 0, "true", None])
    def test_non_bool_issue_flag_is_rejected(self, value):
        with pytest.raises(ValueError, match="has_issue"):
            make_trial(has_issue=value)

    def test_naive_created_at_is_rejected(self):
        with pytest.raises(ValueError, match="created_at"):
            make_trial(created_at=datetime(2030, 1, 1, 12, 0))

    def test_trial_is_immutable(self):
        trial = make_trial()

        with pytest.raises(FrozenInstanceError):
            trial.entered_time = 99.0


class TestExperiment:
    def test_valid_experiment_defaults(self):
        experiment = make_experiment()

        assert experiment.status is ExperimentStatus.DRAFT
        assert experiment.revision_number == 1
        assert experiment.trials == ()
        assert experiment.prediction is None
        assert experiment.simulation is None
        assert experiment.theory is None

    def test_lists_are_converted_to_immutable_tuples(self):
        experiment = make_experiment(trials=[make_trial()])

        assert isinstance(experiment.trials, tuple)
        assert len(experiment.trials) == 1

    def test_multiple_trials_are_preserved(self):
        trials = [
            make_trial(trial_number=1),
            make_trial(trial_number=2, entered_time=14.4),
            make_trial(trial_number=3, entered_time=14.1),
        ]

        experiment = make_experiment(trials=trials)

        assert [trial.trial_number for trial in experiment.trials] == [
            1,
            2,
            3,
        ]
        assert experiment.trials[1].entered_time == pytest.approx(14.4)

    def test_theory_and_simulation_remain_separate(self):
        simulation = make_simulation(simulated_period_s=1.43)
        theory = make_theory(theoretical_period_s=1.41)
        experiment = make_experiment(
            simulation=simulation, theory=theory
        )

        assert experiment.simulation is simulation
        assert experiment.theory is theory
        assert (
            experiment.simulation.simulated_period_s
            != experiment.theory.theoretical_period_s
        )

    def test_physical_observation_is_not_overwritten(self):
        trial = make_trial(
            entered_length=0.5,
            length_unit="m",
            entered_time=14.2,
            time_unit="s",
        )
        experiment = make_experiment(
            trials=[trial],
            prediction=make_prediction(),
            simulation=make_simulation(),
            theory=make_theory(),
            explanation="Observed with a stopwatch.",
        )

        assert experiment.trials[0].entered_length == pytest.approx(0.5)
        assert experiment.trials[0].entered_time == pytest.approx(14.2)
        assert experiment.trials[0].calculated_period_s is None

    def test_duplicate_trial_numbers_are_rejected(self):
        with pytest.raises(ValueError, match="unique"):
            make_experiment(
                trials=[
                    make_trial(trial_number=1),
                    make_trial(trial_number=1),
                ]
            )

    @pytest.mark.parametrize("value", [None, "not-a-uuid", 123, True])
    def test_invalid_experiment_id_is_rejected(self, value):
        with pytest.raises(ValueError, match="experiment_id"):
            make_experiment(experiment_id=value)

    @pytest.mark.parametrize("value", ["", "   ", None, 123])
    def test_invalid_title_is_rejected(self, value):
        with pytest.raises(ValueError, match="title"):
            make_experiment(title=value)

    def test_invalid_configuration_type_is_rejected(self):
        with pytest.raises(ValueError, match="configuration"):
            make_experiment(configuration={"length_m": 0.5})

    @pytest.mark.parametrize(
        "field", ["prediction", "simulation", "theory"]
    )
    def test_invalid_evidence_types_are_rejected(self, field):
        with pytest.raises(ValueError, match=field):
            make_experiment(**{field: "invalid"})

    def test_invalid_trials_collection_is_rejected(self):
        with pytest.raises(ValueError, match="trials"):
            make_experiment(trials="not-a-collection")

    def test_invalid_trial_items_are_rejected(self):
        with pytest.raises(ValueError, match="TrialEvidence"):
            make_experiment(trials=["invalid"])

    @pytest.mark.parametrize("field", ["created_at", "updated_at"])
    def test_naive_timestamps_are_rejected(self, field):
        values = {
            "created_at": NOW,
            "updated_at": NOW + timedelta(minutes=1),
        }
        values[field] = datetime(2030, 1, 1, 12, 0)

        with pytest.raises(ValueError, match=field):
            make_experiment(**values)

    def test_updated_at_cannot_precede_created_at(self):
        with pytest.raises(ValueError, match="updated_at"):
            make_experiment(
                updated_at=NOW - timedelta(seconds=1)
            )

    def test_invalid_status_is_rejected(self):
        with pytest.raises(ValueError, match="status"):
            make_experiment(status="graded")

    @pytest.mark.parametrize("value", [0, -1, True, 1.5, "1"])
    def test_invalid_revision_number_is_rejected(self, value):
        with pytest.raises(ValueError, match="revision_number"):
            make_experiment(revision_number=value)

    def test_experiment_is_immutable(self):
        experiment = make_experiment()

        with pytest.raises(FrozenInstanceError):
            experiment.status = ExperimentStatus.SUBMITTED


class TestExperimentEvidenceSnapshot:
    def test_snapshot_preserves_evidence(self):
        experiment = make_experiment(
            prediction=make_prediction(),
            simulation=make_simulation(),
            theory=make_theory(),
            trials=[make_trial()],
            explanation="Snapshot explanation.",
        )

        snapshot = ExperimentEvidenceSnapshot(
            title=experiment.title,
            configuration=experiment.configuration,
            prediction=experiment.prediction,
            simulation=experiment.simulation,
            theory=experiment.theory,
            trials=experiment.trials,
            explanation=experiment.explanation,
        )

        assert snapshot.title == experiment.title
        assert snapshot.configuration == experiment.configuration
        assert snapshot.prediction == experiment.prediction
        assert snapshot.simulation == experiment.simulation
        assert snapshot.theory == experiment.theory
        assert snapshot.trials == experiment.trials
        assert snapshot.explanation == "Snapshot explanation."

    def test_snapshot_rejects_invalid_evidence_types(self):
        with pytest.raises(ValueError, match="prediction"):
            ExperimentEvidenceSnapshot(
                title="Experiment",
                configuration=make_configuration(),
                prediction="invalid",
            )

    def test_snapshot_rejects_duplicate_trials(self):
        with pytest.raises(ValueError, match="unique"):
            ExperimentEvidenceSnapshot(
                title="Experiment",
                configuration=make_configuration(),
                trials=[make_trial(), make_trial()],
            )

    def test_snapshot_is_immutable(self):
        snapshot = ExperimentEvidenceSnapshot(
            title="Experiment",
            configuration=make_configuration(),
            trials=(make_trial(),),
        )

        with pytest.raises(FrozenInstanceError):
            snapshot.title = "Changed"


def test_experiment_requires_valid_group_id():
    with pytest.raises(ValueError, match="group_id"):
        make_experiment(group_id="not-a-uuid")


def test_experiment_preserves_group_ownership():
    group_id = uuid4()
    experiment = make_experiment(group_id=group_id)
    assert experiment.group_id == group_id


def test_experiment_group_ownership_is_immutable():
    experiment = make_experiment()
    with pytest.raises(FrozenInstanceError):
        experiment.group_id = uuid4()
