"""Serialization round-trips for calorimetry evidence.

Ensures the calorimetry shape in measurement_evidence survives
persistence and never collides with the Vernier/micrometer shape.
"""

from datetime import datetime, timezone
from uuid import uuid4

from app.models.experiment import (
    CalorimetryConfiguration,
    CalorimetryObservation,
    CalorimetryPrediction,
    Experiment,
    ExperimentStatus,
    ExperimentType,
    MeasurementConfiguration,
    MeasurementInstrument,
    MeasurementPrediction,
    MeasurementReading,
)
from app.persistence.experiment_serializers import (
    experiment_from_record,
    experiment_to_record,
    revision_from_record,
    revision_to_record,
)
from app.services.revision import create_experiment_revision

NOW = datetime(2026, 12, 20, 10, 0, tzinfo=timezone.utc)


def _row_from_record(record: dict) -> dict:
    return {
        "experiment_id": record["experiment_id"],
        "group_id": record["group_id"],
        "title": record["title"],
        "configuration": record["configuration"],
        "prediction": record["prediction"],
        "simulation": record["simulation"],
        "theory": record["theory"],
        "trials": record["trials"],
        "explanation": record["explanation"],
        "status": record["status"],
        "revision_number": record["revision_number"],
        "created_at": record["created_at"],
        "updated_at": record["updated_at"],
        "experiment_type": record["experiment_type"],
        "measurement_evidence": record["measurement_evidence"],
    }


def _calorimetry_experiment() -> Experiment:
    return Experiment(
        experiment_id=uuid4(),
        group_id=uuid4(),
        title="Neutralization Calorimetry",
        configuration=None,
        created_at=NOW,
        updated_at=NOW,
        status=ExperimentStatus.IN_PROGRESS,
        revision_number=4,
        experiment_type=ExperimentType.SOLUTION_CALORIMETRY,
        explanation="The mean molar enthalpy is close to the accepted value.",
        calorimetry_configuration=CalorimetryConfiguration(
            solution_mass_g=100.0,
            specific_heat_capacity_j_g_k=4.18,
            calorimeter_heat_capacity_j_k=27.5,
            acid_concentration_mol_l=1.0,
            acid_volume_ml=50.0,
            base_concentration_mol_l=1.0,
            base_volume_ml=50.0,
        ),
        calorimetry_prediction=CalorimetryPrediction(
            submitted_at=NOW,
            predicted_molar_enthalpy_kj_mol=-55.0,
            explanation="Strong acid/base neutralization.",
            confidence=0.7,
        ),
        calorimetry_observations=(
            CalorimetryObservation(
                trial_number=1,
                initial_temperature_c=25.0,
                final_temperature_c=31.0,
                created_at=NOW,
                note="corrected for cooling",
            ),
        ),
    )


def test_calorimetry_experiment_round_trip():
    experiment = _calorimetry_experiment()
    record = experiment_to_record(experiment)

    assert record["measurement_evidence"]["kind"] == "solution-calorimetry"
    assert (
        record["measurement_evidence"]["observations"][0][
            "initial_temperature_c"
        ]
        == 25.0
    )

    restored = experiment_from_record(_row_from_record(record))
    assert restored == experiment


def test_calorimetry_with_no_specification_round_trips():
    experiment = Experiment(
        experiment_id=uuid4(),
        group_id=uuid4(),
        title="Empty Calorimetry",
        configuration=None,
        created_at=NOW,
        updated_at=NOW,
        experiment_type=ExperimentType.SOLUTION_CALORIMETRY,
    )
    record = experiment_to_record(experiment)
    assert record["measurement_evidence"] == {
        "kind": "solution-calorimetry",
        "configuration": None,
        "prediction": None,
        "observations": [],
    }
    assert experiment_from_record(_row_from_record(record)) == experiment


def test_precision_measurement_shape_is_unchanged():
    experiment = Experiment(
        experiment_id=uuid4(),
        group_id=uuid4(),
        title="Vernier",
        configuration=None,
        created_at=NOW,
        updated_at=NOW,
        experiment_type=ExperimentType.VERNIER_CALIPER,
        measurement_configuration=MeasurementConfiguration(
            instrument=MeasurementInstrument.VERNIER_CALIPER,
            zero_error_mm=0.04,
        ),
        measurement_prediction=MeasurementPrediction(
            submitted_at=NOW,
            predicted_value_mm=20.0,
        ),
        measurement_readings=(
            MeasurementReading(
                trial_number=1,
                main_scale_reading_mm=20.0,
                scale_division=0,
                observed_mm=20.0,
                zero_error_mm=0.04,
                corrected_mm=19.96,
                created_at=NOW,
            ),
        ),
    )
    record = experiment_to_record(experiment)
    evidence = record["measurement_evidence"]
    assert "kind" not in evidence
    assert evidence["configuration"]["instrument"] == "vernier_caliper"
    assert experiment_from_record(_row_from_record(record)) == experiment


def test_calorimetry_revision_round_trip():
    experiment = _calorimetry_experiment()
    revision = create_experiment_revision(
        experiment, uuid4(), "calorimetry_observation_1_recorded", NOW
    )
    record = revision_to_record(revision)

    assert record["snapshot"]["calorimetry_configuration"] is not None
    assert len(record["snapshot"]["calorimetry_observations"]) == 1

    restored = revision_from_record(record)
    assert restored.snapshot == revision.snapshot
