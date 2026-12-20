
"""Explicit serializers for experiment, scientific evidence, revisions,
and teacher reviews in PRITHVI LAB.

The serializers return plain Python dictionaries and lists. Psycopg-specific
JSONB wrappers belong in the repository layer, not here.
"""

from collections.abc import Mapping
from datetime import datetime
from typing import Any

from app.models.experiment import (
    Experiment,
    ExperimentEvidenceSnapshot,
    ExperimentRevision,
    ExperimentStatus,
    ExperimentType,
    MeasurementConfiguration,
    MeasurementInstrument,
    MeasurementPrediction,
    MeasurementReading,
    PendulumConfiguration,
    PredictionEvidence,
    SimulationProvenance,
    TheoryProvenance,
    TrialEvidence,
    TrialStatus,
)
from app.models.review import (
    ReviewDecision,
    TeacherReview,
)


# ---------------------------------------------------------------------
# SHARED HELPERS
# ---------------------------------------------------------------------

def _datetime_to_json(value: datetime | None) -> str | None:
    if value is None:
        return None
    return value.isoformat()


def _datetime_from_json(value: str | None) -> datetime | None:
    if value is None:
        return None
    if not isinstance(value, str):
        raise ValueError("Persisted datetime must be an ISO-8601 string.")
    return datetime.fromisoformat(value)


# ---------------------------------------------------------------------
# PENDULUM CONFIGURATION
# ---------------------------------------------------------------------

def configuration_to_record(
    configuration: PendulumConfiguration | None,
) -> dict[str, Any] | None:
    if configuration is None:
        return None
    return {
        "length_m": configuration.length_m,
        "gravity_m_s2": configuration.gravity_m_s2,
        "release_angle_deg": configuration.release_angle_deg,
    }


def configuration_from_record(
    row: Mapping[str, Any] | None,
) -> PendulumConfiguration | None:
    if row is None:
        return None
    return PendulumConfiguration(
        length_m=row["length_m"],
        gravity_m_s2=row["gravity_m_s2"],
        release_angle_deg=row["release_angle_deg"],
    )


# ---------------------------------------------------------------------
# MEASUREMENT EVIDENCE (Vernier caliper / micrometer)
# ---------------------------------------------------------------------

def measurement_configuration_to_record(
    configuration: MeasurementConfiguration | None,
) -> dict[str, Any] | None:
    if configuration is None:
        return None
    return {
        "instrument": configuration.instrument.value,
        "unit": configuration.unit,
        "zero_error_mm": configuration.zero_error_mm,
        "main_scale_division_mm": configuration.main_scale_division_mm,
        "vernier_divisions": configuration.vernier_divisions,
        "pitch_mm": configuration.pitch_mm,
        "thimble_divisions": configuration.thimble_divisions,
        "max_range_mm": configuration.max_range_mm,
    }


def measurement_configuration_from_record(
    row: Mapping[str, Any] | None,
) -> MeasurementConfiguration | None:
    if row is None:
        return None
    return MeasurementConfiguration(
        instrument=MeasurementInstrument(row["instrument"]),
        unit=row.get("unit", "mm"),
        zero_error_mm=row.get("zero_error_mm", 0.0),
        main_scale_division_mm=row.get("main_scale_division_mm", 1.0),
        vernier_divisions=row.get("vernier_divisions", 50),
        pitch_mm=row.get("pitch_mm", 0.5),
        thimble_divisions=row.get("thimble_divisions", 50),
        max_range_mm=row.get("max_range_mm"),
    )


def measurement_prediction_to_record(
    prediction: MeasurementPrediction | None,
) -> dict[str, Any] | None:
    if prediction is None:
        return None
    return {
        "submitted_at": _datetime_to_json(prediction.submitted_at),
        "predicted_value_mm": prediction.predicted_value_mm,
        "explanation": prediction.explanation,
        "confidence": prediction.confidence,
    }


def measurement_prediction_from_record(
    row: Mapping[str, Any] | None,
) -> MeasurementPrediction | None:
    if row is None:
        return None
    submitted_at = _datetime_from_json(row["submitted_at"])
    if submitted_at is None:
        raise ValueError("Measurement prediction submitted_at cannot be null.")
    return MeasurementPrediction(
        submitted_at=submitted_at,
        predicted_value_mm=row["predicted_value_mm"],
        explanation=row.get("explanation"),
        confidence=row.get("confidence"),
    )


def measurement_reading_to_record(
    reading: MeasurementReading,
) -> dict[str, Any]:
    return {
        "trial_number": reading.trial_number,
        "main_scale_reading_mm": reading.main_scale_reading_mm,
        "scale_division": reading.scale_division,
        "observed_mm": reading.observed_mm,
        "zero_error_mm": reading.zero_error_mm,
        "corrected_mm": reading.corrected_mm,
        "created_at": _datetime_to_json(reading.created_at),
        "note": reading.note,
        "status": reading.status.value,
    }


def measurement_reading_from_record(
    row: Mapping[str, Any],
) -> MeasurementReading:
    created_at = _datetime_from_json(row["created_at"])
    if created_at is None:
        raise ValueError("Measurement reading created_at cannot be null.")
    return MeasurementReading(
        trial_number=row["trial_number"],
        main_scale_reading_mm=row["main_scale_reading_mm"],
        scale_division=row["scale_division"],
        observed_mm=row["observed_mm"],
        zero_error_mm=row["zero_error_mm"],
        corrected_mm=row["corrected_mm"],
        created_at=created_at,
        note=row.get("note"),
        status=TrialStatus(row.get("status", "valid")),
    )


def measurement_evidence_to_record(
    configuration: MeasurementConfiguration | None,
    prediction: MeasurementPrediction | None,
    readings: tuple[MeasurementReading, ...],
) -> dict[str, Any] | None:
    if configuration is None and prediction is None and not readings:
        return None
    return {
        "configuration": measurement_configuration_to_record(configuration),
        "prediction": measurement_prediction_to_record(prediction),
        "readings": [measurement_reading_to_record(r) for r in readings],
    }


def measurement_evidence_from_record(row: Mapping[str, Any] | None) -> dict:
    if not row:
        return {
            "configuration": None,
            "prediction": None,
            "readings": (),
        }
    return {
        "configuration": measurement_configuration_from_record(
            row.get("configuration")
        ),
        "prediction": measurement_prediction_from_record(
            row.get("prediction")
        ),
        "readings": tuple(
            measurement_reading_from_record(reading)
            for reading in row.get("readings", [])
        ),
    }


# ---------------------------------------------------------------------
# PREDICTION EVIDENCE
# ---------------------------------------------------------------------

def prediction_to_record(
    prediction: PredictionEvidence | None,
) -> dict[str, Any] | None:
    if prediction is None:
        return None

    return {
        "submitted_at": _datetime_to_json(prediction.submitted_at),
        "predicted_period_s": prediction.predicted_period_s,
        "explanation": prediction.explanation,
        "confidence": prediction.confidence,
    }


def prediction_from_record(
    row: Mapping[str, Any] | None,
) -> PredictionEvidence | None:
    if row is None:
        return None

    submitted_at = _datetime_from_json(row["submitted_at"])
    if submitted_at is None:
        raise ValueError("Prediction submitted_at cannot be null.")

    return PredictionEvidence(
        submitted_at=submitted_at,
        predicted_period_s=row["predicted_period_s"],
        explanation=row["explanation"],
        confidence=row["confidence"],
    )


# ---------------------------------------------------------------------
# SIMULATION PROVENANCE
# ---------------------------------------------------------------------

def simulation_to_record(
    simulation: SimulationProvenance | None,
) -> dict[str, Any] | None:
    if simulation is None:
        return None

    return {
        "configuration": configuration_to_record(
            simulation.configuration
        ),
        "simulated_period_s": simulation.simulated_period_s,
        "simulation_version": simulation.simulation_version,
        "created_at": _datetime_to_json(simulation.created_at),
        "observations": list(simulation.observations),
    }


def simulation_from_record(
    row: Mapping[str, Any] | None,
) -> SimulationProvenance | None:
    if row is None:
        return None

    created_at = _datetime_from_json(row["created_at"])
    if created_at is None:
        raise ValueError("Simulation created_at cannot be null.")

    return SimulationProvenance(
        configuration=configuration_from_record(row["configuration"]),
        simulated_period_s=row["simulated_period_s"],
        simulation_version=row["simulation_version"],
        created_at=created_at,
        observations=tuple(row["observations"]),
    )


# ---------------------------------------------------------------------
# THEORY PROVENANCE
# ---------------------------------------------------------------------

def theory_to_record(
    theory: TheoryProvenance | None,
) -> dict[str, Any] | None:
    if theory is None:
        return None

    return {
        "configuration": configuration_to_record(theory.configuration),
        "theoretical_period_s": theory.theoretical_period_s,
        "model_name": theory.model_name,
        "model_version": theory.model_version,
        "created_at": _datetime_to_json(theory.created_at),
        "assumptions": list(theory.assumptions),
    }


def theory_from_record(
    row: Mapping[str, Any] | None,
) -> TheoryProvenance | None:
    if row is None:
        return None

    return TheoryProvenance(
        configuration=configuration_from_record(row["configuration"]),
        theoretical_period_s=row["theoretical_period_s"],
        model_name=row["model_name"],
        model_version=row["model_version"],
        created_at=_datetime_from_json(row["created_at"]),
        assumptions=tuple(row["assumptions"]),
    )


# ---------------------------------------------------------------------
# PHYSICAL TRIAL EVIDENCE
# ---------------------------------------------------------------------

def trial_to_record(
    trial: TrialEvidence,
) -> dict[str, Any]:
    return {
        "trial_number": trial.trial_number,
        "entered_length": trial.entered_length,
        "length_unit": trial.length_unit,
        "entered_time": trial.entered_time,
        "time_unit": trial.time_unit,
        "oscillations_count": trial.oscillations_count,
        "created_at": _datetime_to_json(trial.created_at),
        "calculated_period_s": trial.calculated_period_s,
        "status": trial.status.value,
        "has_issue": trial.has_issue,
        "issue_note": trial.issue_note,
    }


def trial_from_record(
    row: Mapping[str, Any],
) -> TrialEvidence:
    created_at = _datetime_from_json(row["created_at"])
    if created_at is None:
        raise ValueError("Trial created_at cannot be null.")

    return TrialEvidence(
        trial_number=row["trial_number"],
        entered_length=row["entered_length"],
        length_unit=row["length_unit"],
        entered_time=row["entered_time"],
        time_unit=row["time_unit"],
        oscillations_count=row["oscillations_count"],
        created_at=created_at,
        calculated_period_s=row["calculated_period_s"],
        status=TrialStatus(row["status"]),
        has_issue=row["has_issue"],
        issue_note=row["issue_note"],
    )


# ---------------------------------------------------------------------
# EXPERIMENT EVIDENCE SNAPSHOT
# ---------------------------------------------------------------------

def snapshot_to_record(
    snapshot: ExperimentEvidenceSnapshot,
) -> dict[str, Any]:
    return {
        "title": snapshot.title,
        "configuration": configuration_to_record(snapshot.configuration),
        "prediction": prediction_to_record(snapshot.prediction),
        "simulation": simulation_to_record(snapshot.simulation),
        "theory": theory_to_record(snapshot.theory),
        "trials": [trial_to_record(trial) for trial in snapshot.trials],
        "explanation": snapshot.explanation,
        "experiment_type": snapshot.experiment_type.value,
        "measurement_configuration": measurement_configuration_to_record(
            snapshot.measurement_configuration
        ),
        "measurement_prediction": measurement_prediction_to_record(
            snapshot.measurement_prediction
        ),
        "measurement_readings": [
            measurement_reading_to_record(reading)
            for reading in snapshot.measurement_readings
        ],
    }


def snapshot_from_record(
    row: Mapping[str, Any],
) -> ExperimentEvidenceSnapshot:
    return ExperimentEvidenceSnapshot(
        title=row["title"],
        configuration=configuration_from_record(row.get("configuration")),
        prediction=prediction_from_record(row["prediction"]),
        simulation=simulation_from_record(row["simulation"]),
        theory=theory_from_record(row["theory"]),
        trials=tuple(
            trial_from_record(trial) for trial in row["trials"]
        ),
        explanation=row["explanation"],
        experiment_type=ExperimentType(
            row.get("experiment_type", ExperimentType.PENDULUM.value)
        ),
        measurement_configuration=measurement_configuration_from_record(
            row.get("measurement_configuration")
        ),
        measurement_prediction=measurement_prediction_from_record(
            row.get("measurement_prediction")
        ),
        measurement_readings=tuple(
            measurement_reading_from_record(reading)
            for reading in row.get("measurement_readings", [])
        ),
    )


# ---------------------------------------------------------------------
# EXPERIMENT AGGREGATE
# ---------------------------------------------------------------------

def experiment_to_record(
    experiment: Experiment,
) -> dict[str, Any]:
    return {
        "experiment_id": experiment.experiment_id,
        "group_id": experiment.group_id,
        "title": experiment.title,
        "configuration": configuration_to_record(
            experiment.configuration
        ),
        "prediction": prediction_to_record(experiment.prediction),
        "simulation": simulation_to_record(experiment.simulation),
        "theory": theory_to_record(experiment.theory),
        "trials": [
            trial_to_record(trial) for trial in experiment.trials
        ],
        "explanation": experiment.explanation,
        "status": experiment.status.value,
        "revision_number": experiment.revision_number,
        "created_at": experiment.created_at,
        "updated_at": experiment.updated_at,
        "experiment_type": experiment.experiment_type.value,
        "measurement_evidence": measurement_evidence_to_record(
            experiment.measurement_configuration,
            experiment.measurement_prediction,
            experiment.measurement_readings,
        ),
    }


def experiment_from_record(
    row: Mapping[str, Any],
) -> Experiment:
    measurement = measurement_evidence_from_record(
        row.get("measurement_evidence")
    )
    return Experiment(
        experiment_id=row["experiment_id"],
        group_id=row["group_id"],
        title=row["title"],
        configuration=configuration_from_record(row["configuration"]),
        created_at=row["created_at"],
        updated_at=row["updated_at"],
        prediction=prediction_from_record(row["prediction"]),
        simulation=simulation_from_record(row["simulation"]),
        theory=theory_from_record(row["theory"]),
        trials=tuple(
            trial_from_record(trial) for trial in row["trials"]
        ),
        explanation=row["explanation"],
        status=ExperimentStatus(row["status"]),
        revision_number=row["revision_number"],
        experiment_type=ExperimentType(
            row.get("experiment_type", ExperimentType.PENDULUM.value)
        ),
        measurement_configuration=measurement["configuration"],
        measurement_prediction=measurement["prediction"],
        measurement_readings=measurement["readings"],
    )


# ---------------------------------------------------------------------
# IMMUTABLE EXPERIMENT REVISIONS
# ---------------------------------------------------------------------

def revision_to_record(
    revision: ExperimentRevision,
) -> dict[str, Any]:
    return {
        "revision_id": revision.revision_id,
        "experiment_id": revision.experiment_id,
        "revision_number": revision.revision_number,
        "snapshot": snapshot_to_record(revision.snapshot),
        "created_by_actor_id": revision.created_by_actor_id,
        "reason": revision.reason,
        "created_at": revision.created_at,
    }


def revision_from_record(
    row: Mapping[str, Any],
) -> ExperimentRevision:
    return ExperimentRevision(
        revision_id=row["revision_id"],
        experiment_id=row["experiment_id"],
        revision_number=row["revision_number"],
        snapshot=snapshot_from_record(row["snapshot"]),
        created_by_actor_id=row["created_by_actor_id"],
        reason=row["reason"],
        created_at=row["created_at"],
    )


# ---------------------------------------------------------------------
# TEACHER REVIEWS
# ---------------------------------------------------------------------

def review_to_record(
    review: TeacherReview,
) -> dict[str, Any]:
    return {
        "review_id": review.review_id,
        "experiment_id": review.experiment_id,
        "reviewer_actor_id": review.reviewer_actor_id,
        "decision": review.decision.value,
        "feedback": review.feedback,
        "created_at": review.created_at,
        "reviewed_revision_number": review.reviewed_revision_number,
    }


def review_from_record(
    row: Mapping[str, Any],
) -> TeacherReview:
    return TeacherReview(
        review_id=row["review_id"],
        experiment_id=row["experiment_id"],
        reviewer_actor_id=row["reviewer_actor_id"],
        decision=ReviewDecision(row["decision"]),
        feedback=row["feedback"],
        created_at=row["created_at"],
        reviewed_revision_number=row.get("reviewed_revision_number"),
    )
