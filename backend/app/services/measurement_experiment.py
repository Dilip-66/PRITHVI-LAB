"""Application workflow for Vernier caliper and micrometer investigations.

Raw scale readings are preserved exactly as entered; the observed and
corrected values are always derived by the scientific engine and stored
alongside them. Nothing is simulated or fabricated.
"""

from dataclasses import replace
from datetime import datetime
from uuid import UUID, uuid4

from app.core.domain_errors import ConflictError, InvalidStateTransitionError
from app.models.experiment import (
    MEASUREMENT_INSTRUMENT_TO_TYPE,
    Experiment,
    ExperimentStatus,
    ExperimentType,
    MeasurementConfiguration,
    MeasurementInstrument,
    MeasurementPrediction,
    MeasurementReading,
    TrialStatus,
)
from app.models.identity import Actor
from app.scientific_engine.measurement import (
    MeasurementError,
    corrected_reading,
    micrometer_observed,
    quantize,
    summarize_readings,
    vernier_observed,
)
from app.services.experiment_lifecycle import transition_experiment
from app.services.experiment_service_base import ExperimentServiceBase

_MEASUREMENT_TYPES = (
    ExperimentType.VERNIER_CALIPER,
    ExperimentType.MICROMETER,
)


class MeasurementExperimentService(ExperimentServiceBase):
    """Manage student-owned precision measurement evidence."""

    EXPERIMENT_TYPES = _MEASUREMENT_TYPES

    # ------------------------------------------------------------------ #
    # Helpers                                                            #
    # ------------------------------------------------------------------ #

    @staticmethod
    def _require_measurement_configuration(
        experiment: Experiment,
    ) -> MeasurementConfiguration:
        if experiment.measurement_configuration is None:
            raise ConflictError(
                "This experiment has no measurement configuration."
            )
        return experiment.measurement_configuration

    @staticmethod
    def _observed_reading(
        configuration: MeasurementConfiguration,
        main_scale_reading_mm: float,
        scale_division: int,
    ) -> float:
        if configuration.instrument is MeasurementInstrument.VERNIER_CALIPER:
            value = vernier_observed(
                main_scale_reading_mm,
                scale_division,
                main_scale_division_mm=configuration.main_scale_division_mm,
                vernier_divisions=configuration.vernier_divisions,
            )
        else:
            value = micrometer_observed(
                main_scale_reading_mm,
                scale_division,
                pitch_mm=configuration.pitch_mm,
                thimble_divisions=configuration.thimble_divisions,
            )

        if (
            configuration.max_range_mm is not None
            and value > quantize(
                _decimal(configuration.max_range_mm),
                _decimal(configuration.least_count_mm),
            )
        ):
            raise MeasurementError(
                "The reading exceeds this instrument's measuring range."
            )
        return float(value)

    # ------------------------------------------------------------------ #
    # Commands                                                           #
    # ------------------------------------------------------------------ #

    def create_experiment(
        self,
        actor: Actor,
        group_id: UUID,
        *,
        title: str,
        instrument: MeasurementInstrument | str,
        unit: str = "mm",
        zero_error_mm: float = 0.0,
        main_scale_division_mm: float = 1.0,
        vernier_divisions: int = 50,
        pitch_mm: float = 0.5,
        thimble_divisions: int = 50,
        max_range_mm: float | None = None,
        now: datetime | None = None,
    ) -> Experiment:
        created_at = now or self._now()

        group = self.uow.groups.get_by_id_for_update(group_id)
        self._require_active_member(actor, group)

        if not group.accepts_new_members():
            raise ConflictError(
                "This group is archived and no longer accepts experiments."
            )

        configuration = MeasurementConfiguration(
            instrument=instrument,
            unit=unit,
            zero_error_mm=zero_error_mm,
            main_scale_division_mm=main_scale_division_mm,
            vernier_divisions=vernier_divisions,
            pitch_mm=pitch_mm,
            thimble_divisions=thimble_divisions,
            max_range_mm=max_range_mm,
        )

        experiment = Experiment(
            experiment_id=uuid4(),
            group_id=group.group_id,
            title=title,
            configuration=None,
            created_at=created_at,
            updated_at=created_at,
            status=ExperimentStatus.DRAFT,
            revision_number=1,
            experiment_type=MEASUREMENT_INSTRUMENT_TO_TYPE[
                configuration.instrument
            ],
            measurement_configuration=configuration,
        )

        self.uow.experiments.save(experiment)
        return experiment

    def update_configuration(
        self,
        experiment_id: UUID,
        actor: Actor,
        *,
        unit: str | None = None,
        zero_error_mm: float | None = None,
        main_scale_division_mm: float | None = None,
        vernier_divisions: int | None = None,
        pitch_mm: float | None = None,
        thimble_divisions: int | None = None,
        max_range_mm: float | None = None,
        now: datetime | None = None,
    ) -> Experiment:
        """Refine the instrument specification before any reading exists."""
        moment = now or self._now()
        experiment, _ = self._load_experiment_for_actor(
            experiment_id, actor, for_update=True
        )
        self._ensure_mutable(experiment)

        if experiment.measurement_readings:
            raise ConflictError(
                "The instrument configuration is locked once readings exist."
            )

        current = self._require_measurement_configuration(experiment)
        updated = MeasurementConfiguration(
            instrument=current.instrument,
            unit=unit if unit is not None else current.unit,
            zero_error_mm=(
                zero_error_mm
                if zero_error_mm is not None
                else current.zero_error_mm
            ),
            main_scale_division_mm=(
                main_scale_division_mm
                if main_scale_division_mm is not None
                else current.main_scale_division_mm
            ),
            vernier_divisions=(
                vernier_divisions
                if vernier_divisions is not None
                else current.vernier_divisions
            ),
            pitch_mm=pitch_mm if pitch_mm is not None else current.pitch_mm,
            thimble_divisions=(
                thimble_divisions
                if thimble_divisions is not None
                else current.thimble_divisions
            ),
            max_range_mm=(
                max_range_mm
                if max_range_mm is not None
                else current.max_range_mm
            ),
        )

        experiment = replace(
            experiment,
            measurement_configuration=updated,
            updated_at=moment,
        )
        return self._record_revision(
            experiment, actor, "measurement_configuration_updated", moment
        )

    def save_prediction(
        self,
        experiment_id: UUID,
        actor: Actor,
        *,
        predicted_value_mm: float,
        explanation: str | None,
        confidence: float | None,
        now: datetime | None = None,
    ) -> Experiment:
        moment = now or self._now()
        experiment, _ = self._load_experiment_for_actor(
            experiment_id, actor, for_update=True
        )
        self._ensure_mutable(experiment)

        experiment = replace(
            experiment,
            measurement_prediction=MeasurementPrediction(
                submitted_at=moment,
                predicted_value_mm=predicted_value_mm,
                explanation=explanation,
                confidence=confidence,
            ),
            updated_at=moment,
        )
        experiment = self._advance_to_in_progress(experiment, moment)
        return self._record_revision(
            experiment, actor, "prediction_saved", moment
        )

    def add_reading(
        self,
        experiment_id: UUID,
        actor: Actor,
        *,
        main_scale_reading_mm: float,
        scale_division: int,
        trial_number: int | None = None,
        note: str | None = None,
        now: datetime | None = None,
    ) -> Experiment:
        moment = now or self._now()
        experiment, _ = self._load_experiment_for_actor(
            experiment_id, actor, for_update=True
        )
        self._ensure_mutable(experiment)
        configuration = self._require_measurement_configuration(experiment)

        next_number = (
            trial_number
            if trial_number is not None
            else (
                max(
                    (r.trial_number for r in experiment.measurement_readings),
                    default=0,
                )
                + 1
            )
        )
        if any(
            reading.trial_number == next_number
            for reading in experiment.measurement_readings
        ):
            raise ConflictError(
                f"Reading {next_number} already exists. Readings are never "
                "overwritten; record the next trial number instead."
            )

        observed = self._observed_reading(
            configuration, main_scale_reading_mm, scale_division
        )
        corrected = float(
            corrected_reading(observed, configuration.zero_error_mm)
        )

        reading = MeasurementReading(
            trial_number=next_number,
            main_scale_reading_mm=main_scale_reading_mm,
            scale_division=scale_division,
            observed_mm=observed,
            zero_error_mm=configuration.zero_error_mm,
            corrected_mm=corrected,
            created_at=moment,
            note=note,
            status=TrialStatus.VALID,
        )

        experiment = replace(
            experiment,
            measurement_readings=(
                *experiment.measurement_readings,
                reading,
            ),
            updated_at=moment,
        )
        experiment = self._advance_to_in_progress(experiment, moment)
        return self._record_revision(
            experiment,
            actor,
            f"measurement_{next_number}_recorded",
            moment,
        )

    def save_explanation(
        self,
        experiment_id: UUID,
        actor: Actor,
        *,
        explanation: str,
        now: datetime | None = None,
    ) -> Experiment:
        moment = now or self._now()
        experiment, _ = self._load_experiment_for_actor(
            experiment_id, actor, for_update=True
        )
        self._ensure_mutable(experiment)

        experiment = replace(
            experiment,
            explanation=explanation,
            updated_at=moment,
        )
        experiment = self._advance_to_in_progress(experiment, moment)
        return self._record_revision(
            experiment, actor, "explanation_saved", moment
        )

    def submit_experiment(
        self,
        experiment_id: UUID,
        actor: Actor,
        *,
        reason: str | None,
        now: datetime | None = None,
    ) -> Experiment:
        moment = now or self._now()
        experiment, _ = self._load_experiment_for_actor(
            experiment_id, actor, for_update=True
        )

        if experiment.status is ExperimentStatus.SUBMITTED:
            raise ConflictError(
                "This experiment has already been submitted and is "
                "locked for review."
            )
        if experiment.status is ExperimentStatus.REVIEWED:
            raise ConflictError(
                "This experiment has been reviewed and is locked."
            )
        self._ensure_mutable(experiment)

        missing: list[str] = []
        if experiment.measurement_prediction is None:
            missing.append("a committed prediction")
        if not experiment.measurement_readings:
            missing.append("at least one measurement reading")
        if missing:
            raise ConflictError(
                "Before submitting, provide "
                + " and ".join(missing)
                + "."
            )

        try:
            experiment = self._advance_to_in_progress(experiment, moment)
            experiment = transition_experiment(
                experiment,
                ExperimentStatus.SUBMITTED,
                moment,
            )
        except InvalidStateTransitionError as exc:
            raise ConflictError(str(exc)) from exc

        return self._record_revision(
            experiment,
            actor,
            reason or "submitted_for_review",
            moment,
        )

    # ------------------------------------------------------------------ #
    # Queries                                                            #
    # ------------------------------------------------------------------ #

    def get_experiment(
        self,
        experiment_id: UUID,
        actor: Actor,
    ) -> Experiment:
        experiment, _ = self._load_experiment_for_actor(
            experiment_id, actor
        )
        return experiment

    def compute_results(
        self,
        experiment_id: UUID,
        actor: Actor,
    ) -> dict:
        experiment = self.get_experiment(experiment_id, actor)
        configuration = self._require_measurement_configuration(experiment)

        corrected = [
            reading.corrected_mm
            for reading in experiment.measurement_readings
            if reading.status is TrialStatus.VALID
        ]
        if not corrected:
            raise ConflictError(
                "Results require at least one valid reading."
            )

        summary = summarize_readings(
            corrected,
            resolution_mm=configuration.least_count_mm,
        )

        mean_corrected = float(summary["mean_mm"])
        predicted = (
            experiment.measurement_prediction.predicted_value_mm
            if experiment.measurement_prediction is not None
            else None
        )
        prediction_absolute_error_mm = None
        prediction_percentage_error_percent = None
        if predicted is not None:
            prediction_absolute_error_mm = abs(mean_corrected - predicted)
            if predicted != 0:
                prediction_percentage_error_percent = (
                    prediction_absolute_error_mm / predicted
                ) * 100

        return {
            "experiment_id": experiment.experiment_id,
            "instrument": configuration.instrument.value,
            "unit": configuration.unit,
            "least_count_mm": configuration.least_count_mm,
            "zero_error_mm": configuration.zero_error_mm,
            "zero_correction_mm": configuration.zero_correction_mm,
            "number_of_readings": summary["count"],
            "trial_corrected_mm": corrected,
            "mean_corrected_mm": mean_corrected,
            "standard_deviation_mm": (
                float(summary["standard_deviation_mm"])
                if summary["standard_deviation_mm"] is not None
                else None
            ),
            "standard_error_mm": (
                float(summary["standard_error_mm"])
                if summary["standard_error_mm"] is not None
                else None
            ),
            "combined_uncertainty_mm": (
                float(summary["combined_uncertainty_mm"])
                if summary["combined_uncertainty_mm"] is not None
                else None
            ),
            "predicted_value_mm": predicted,
            "prediction_absolute_error_mm": prediction_absolute_error_mm,
            "prediction_percentage_error_percent": (
                prediction_percentage_error_percent
            ),
        }


def _decimal(value: float):
    from decimal import Decimal

    return Decimal(str(value))
