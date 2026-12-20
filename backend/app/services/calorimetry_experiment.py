"""Application workflow for Solution Calorimetry investigations.

Only measured temperatures are ever stored as observations. Every derived
quantity (temperature change, heats and molar enthalpy) is recomputed by
the scientific engine from the preserved raw temperatures and the locked
configuration. Nothing is simulated or fabricated.

The evidence is stored in the existing ``measurement_evidence`` JSONB
column under a calorimetry-specific shape; it is never forced into the
Vernier/micrometer instrument structure.
"""

from dataclasses import replace
from datetime import datetime
from uuid import UUID, uuid4

from app.core.domain_errors import ConflictError, InvalidStateTransitionError
from app.models.experiment import (
    CalorimetryConfiguration,
    CalorimetryObservation,
    CalorimetryPrediction,
    Experiment,
    ExperimentStatus,
    ExperimentType,
    TrialStatus,
)
from app.models.identity import Actor
from app.scientific_engine.calorimetry import (
    compute_observation,
    prediction_error,
    summarize_molar_enthalpies,
)
from app.services.experiment_lifecycle import transition_experiment
from app.services.experiment_service_base import ExperimentServiceBase


class CalorimetryExperimentService(ExperimentServiceBase):
    """Manage student-owned solution calorimetry evidence."""

    EXPERIMENT_TYPES = (ExperimentType.SOLUTION_CALORIMETRY,)

    # ------------------------------------------------------------------ #
    # Helpers                                                            #
    # ------------------------------------------------------------------ #

    @staticmethod
    def _require_configuration(
        experiment: Experiment,
    ) -> CalorimetryConfiguration:
        if experiment.calorimetry_configuration is None:
            raise ConflictError(
                "This investigation has no solution/calorimeter "
                "specification yet. Enter it before recording observations."
            )
        return experiment.calorimetry_configuration

    @staticmethod
    def _build_configuration(
        *,
        solution_mass_g,
        specific_heat_capacity_j_g_k,
        calorimeter_heat_capacity_j_k,
        acid_concentration_mol_l,
        acid_volume_ml,
        base_concentration_mol_l,
        base_volume_ml,
    ) -> CalorimetryConfiguration | None:
        values = {
            "solution_mass_g": solution_mass_g,
            "specific_heat_capacity_j_g_k": specific_heat_capacity_j_g_k,
            "acid_concentration_mol_l": acid_concentration_mol_l,
            "acid_volume_ml": acid_volume_ml,
            "base_concentration_mol_l": base_concentration_mol_l,
            "base_volume_ml": base_volume_ml,
        }
        missing = [name for name, value in values.items() if value is None]
        if len(missing) == len(values):
            return None
        if missing:
            raise ValueError(
                "Incomplete calorimetry specification; missing: "
                + ", ".join(missing)
                + "."
            )
        return CalorimetryConfiguration(
            solution_mass_g=values["solution_mass_g"],
            specific_heat_capacity_j_g_k=(
                values["specific_heat_capacity_j_g_k"]
            ),
            calorimeter_heat_capacity_j_k=(
                calorimeter_heat_capacity_j_k or 0.0
            ),
            acid_concentration_mol_l=values["acid_concentration_mol_l"],
            acid_volume_ml=values["acid_volume_ml"],
            base_concentration_mol_l=values["base_concentration_mol_l"],
            base_volume_ml=values["base_volume_ml"],
        )

    @staticmethod
    def _derive(
        configuration: CalorimetryConfiguration, observation
    ) -> dict:
        return compute_observation(
            solution_mass_g=configuration.solution_mass_g,
            specific_heat_capacity_j_g_k=(
                configuration.specific_heat_capacity_j_g_k
            ),
            calorimeter_heat_capacity_j_k=(
                configuration.calorimeter_heat_capacity_j_k
            ),
            acid_concentration_mol_l=(
                configuration.acid_concentration_mol_l
            ),
            acid_volume_ml=configuration.acid_volume_ml,
            base_concentration_mol_l=(
                configuration.base_concentration_mol_l
            ),
            base_volume_ml=configuration.base_volume_ml,
            initial_temperature_c=observation.initial_temperature_c,
            final_temperature_c=observation.final_temperature_c,
        )

    # ------------------------------------------------------------------ #
    # Commands                                                           #
    # ------------------------------------------------------------------ #

    def create_experiment(
        self,
        actor: Actor,
        group_id: UUID,
        *,
        title: str,
        solution_mass_g: float | None = None,
        specific_heat_capacity_j_g_k: float | None = None,
        calorimeter_heat_capacity_j_k: float = 0.0,
        acid_concentration_mol_l: float | None = None,
        acid_volume_ml: float | None = None,
        base_concentration_mol_l: float | None = None,
        base_volume_ml: float | None = None,
        now: datetime | None = None,
    ) -> Experiment:
        created_at = now or self._now()

        group = self.uow.groups.get_by_id_for_update(group_id)
        self._require_active_member(actor, group)

        if not group.accepts_new_members():
            raise ConflictError(
                "This group is archived and no longer accepts experiments."
            )

        configuration = self._build_configuration(
            solution_mass_g=solution_mass_g,
            specific_heat_capacity_j_g_k=specific_heat_capacity_j_g_k,
            calorimeter_heat_capacity_j_k=calorimeter_heat_capacity_j_k,
            acid_concentration_mol_l=acid_concentration_mol_l,
            acid_volume_ml=acid_volume_ml,
            base_concentration_mol_l=base_concentration_mol_l,
            base_volume_ml=base_volume_ml,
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
            experiment_type=ExperimentType.SOLUTION_CALORIMETRY,
            calorimetry_configuration=configuration,
        )

        self.uow.experiments.save(experiment)
        return experiment

    def update_configuration(
        self,
        experiment_id: UUID,
        actor: Actor,
        *,
        solution_mass_g: float | None = None,
        specific_heat_capacity_j_g_k: float | None = None,
        calorimeter_heat_capacity_j_k: float | None = None,
        acid_concentration_mol_l: float | None = None,
        acid_volume_ml: float | None = None,
        base_concentration_mol_l: float | None = None,
        base_volume_ml: float | None = None,
        now: datetime | None = None,
    ) -> Experiment:
        """Set or refine the specification before any observation exists."""
        moment = now or self._now()
        experiment, _ = self._load_experiment_for_actor(
            experiment_id, actor, for_update=True
        )
        self._ensure_mutable(experiment)

        if experiment.calorimetry_observations:
            raise ConflictError(
                "The solution/calorimeter specification is locked once "
                "observations exist."
            )

        current = experiment.calorimetry_configuration
        supplied = {
            "solution_mass_g": solution_mass_g,
            "specific_heat_capacity_j_g_k": specific_heat_capacity_j_g_k,
            "calorimeter_heat_capacity_j_k": (
                calorimeter_heat_capacity_j_k
            ),
            "acid_concentration_mol_l": acid_concentration_mol_l,
            "acid_volume_ml": acid_volume_ml,
            "base_concentration_mol_l": base_concentration_mol_l,
            "base_volume_ml": base_volume_ml,
        }

        def merged(name: str):
            if supplied[name] is not None:
                return supplied[name]
            if current is not None:
                return getattr(current, name)
            return None

        configuration = self._build_configuration(
            solution_mass_g=merged("solution_mass_g"),
            specific_heat_capacity_j_g_k=merged(
                "specific_heat_capacity_j_g_k"
            ),
            calorimeter_heat_capacity_j_k=merged(
                "calorimeter_heat_capacity_j_k"
            ),
            acid_concentration_mol_l=merged(
                "acid_concentration_mol_l"
            ),
            acid_volume_ml=merged("acid_volume_ml"),
            base_concentration_mol_l=merged(
                "base_concentration_mol_l"
            ),
            base_volume_ml=merged("base_volume_ml"),
        )
        if configuration is None:
            raise ValueError(
                "A complete solution/calorimeter specification is required."
            )

        experiment = replace(
            experiment,
            calorimetry_configuration=configuration,
            updated_at=moment,
        )
        return self._record_revision(
            experiment, actor, "calorimetry_configuration_updated", moment
        )

    def save_prediction(
        self,
        experiment_id: UUID,
        actor: Actor,
        *,
        predicted_molar_enthalpy_kj_mol: float,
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
            calorimetry_prediction=CalorimetryPrediction(
                submitted_at=moment,
                predicted_molar_enthalpy_kj_mol=(
                    predicted_molar_enthalpy_kj_mol
                ),
                explanation=explanation,
                confidence=confidence,
            ),
            updated_at=moment,
        )
        experiment = self._advance_to_in_progress(experiment, moment)
        return self._record_revision(
            experiment, actor, "prediction_saved", moment
        )

    def add_observation(
        self,
        experiment_id: UUID,
        actor: Actor,
        *,
        initial_temperature_c: float,
        final_temperature_c: float,
        trial_number: int | None = None,
        note: str | None = None,
        now: datetime | None = None,
    ) -> Experiment:
        moment = now or self._now()
        experiment, _ = self._load_experiment_for_actor(
            experiment_id, actor, for_update=True
        )
        self._ensure_mutable(experiment)
        configuration = self._require_configuration(experiment)

        next_number = (
            trial_number
            if trial_number is not None
            else (
                max(
                    (
                        observation.trial_number
                        for observation in experiment.calorimetry_observations
                    ),
                    default=0,
                )
                + 1
            )
        )
        if any(
            observation.trial_number == next_number
            for observation in experiment.calorimetry_observations
        ):
            raise ConflictError(
                f"Observation {next_number} already exists. Observations "
                "are never overwritten; record the next trial number "
                "instead."
            )

        observation = CalorimetryObservation(
            trial_number=next_number,
            initial_temperature_c=initial_temperature_c,
            final_temperature_c=final_temperature_c,
            created_at=moment,
            note=note,
            status=TrialStatus.VALID,
        )
        # Validate the raw temperatures against the locked specification
        # before preserving them.
        self._derive(configuration, observation)

        experiment = replace(
            experiment,
            calorimetry_observations=(
                *experiment.calorimetry_observations,
                observation,
            ),
            updated_at=moment,
        )
        experiment = self._advance_to_in_progress(experiment, moment)
        return self._record_revision(
            experiment,
            actor,
            f"calorimetry_observation_{next_number}_recorded",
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
        if experiment.calorimetry_configuration is None:
            missing.append("a solution/calorimeter specification")
        if experiment.calorimetry_prediction is None:
            missing.append("a committed prediction")
        if not experiment.calorimetry_observations:
            missing.append("at least one temperature observation")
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
        results = derive_calorimetry_results(experiment)
        if results is None:
            self._require_configuration(experiment)
            raise ConflictError(
                "Results require at least one valid temperature observation."
            )
        return results


def derive_calorimetry_results(experiment: Experiment) -> dict | None:
    """Pure derivation shared by the API, teacher review and exports.

    Returns None when the investigation has no specification or no valid
    observation yet; never fabricates a value.
    """
    configuration = experiment.calorimetry_configuration
    if configuration is None:
        return None

    valid = [
        observation
        for observation in experiment.calorimetry_observations
        if observation.status is TrialStatus.VALID
    ]
    if not valid:
        return None

    derived = [
        compute_observation(
            solution_mass_g=configuration.solution_mass_g,
            specific_heat_capacity_j_g_k=(
                configuration.specific_heat_capacity_j_g_k
            ),
            calorimeter_heat_capacity_j_k=(
                configuration.calorimeter_heat_capacity_j_k
            ),
            acid_concentration_mol_l=(
                configuration.acid_concentration_mol_l
            ),
            acid_volume_ml=configuration.acid_volume_ml,
            base_concentration_mol_l=(
                configuration.base_concentration_mol_l
            ),
            base_volume_ml=configuration.base_volume_ml,
            initial_temperature_c=observation.initial_temperature_c,
            final_temperature_c=observation.final_temperature_c,
        )
        for observation in valid
    ]
    enthalpies = [item["molar_enthalpy_kj_mol"] for item in derived]
    summary = summarize_molar_enthalpies(enthalpies)

    predicted = (
        experiment.calorimetry_prediction.predicted_molar_enthalpy_kj_mol
        if experiment.calorimetry_prediction is not None
        else None
    )
    error = (
        prediction_error(predicted, summary["mean_kj_mol"])
        if predicted is not None
        else None
    )

    first = derived[0]
    return {
        "experiment_id": experiment.experiment_id,
        "number_of_observations": summary["count"],
        "solution_mass_g": configuration.solution_mass_g,
        "specific_heat_capacity_j_g_k": (
            configuration.specific_heat_capacity_j_g_k
        ),
        "calorimeter_heat_capacity_j_k": (
            configuration.calorimeter_heat_capacity_j_k
        ),
        "acid_mol": float(first["acid_mol"]),
        "base_mol": float(first["base_mol"]),
        "limiting_reagent": first["limiting_reagent"],
        "moles_neutralized_mol": float(first["moles_neutralized_mol"]),
        "observation_results": [
            {
                "trial_number": observation.trial_number,
                "initial_temperature_c": float(
                    item["initial_temperature_c"]
                ),
                "final_temperature_c": float(
                    item["final_temperature_c"]
                ),
                "delta_t_c": float(item["delta_t_c"]),
                "q_solution_j": float(item["q_solution_j"]),
                "q_calorimeter_j": float(item["q_calorimeter_j"]),
                "q_reaction_j": float(item["q_reaction_j"]),
                "heat_released_kj": float(item["heat_released_kj"]),
                "molar_enthalpy_kj_mol": float(
                    item["molar_enthalpy_kj_mol"]
                ),
            }
            for observation, item in zip(valid, derived, strict=True)
        ],
        "mean_molar_enthalpy_kj_mol": float(summary["mean_kj_mol"]),
        "standard_deviation_kj_mol": (
            float(summary["standard_deviation_kj_mol"])
            if summary["standard_deviation_kj_mol"] is not None
            else None
        ),
        "standard_error_kj_mol": (
            float(summary["standard_error_kj_mol"])
            if summary["standard_error_kj_mol"] is not None
            else None
        ),
        "predicted_molar_enthalpy_kj_mol": predicted,
        "prediction_absolute_error_kj_mol": (
            float(error["absolute_error_kj_mol"])
            if error is not None
            else None
        ),
        "prediction_percentage_error_percent": (
            float(error["percentage_error_percent"])
            if error is not None
            and error["percentage_error_percent"] is not None
            else None
        ),
        "assumptions": list(first["assumptions"]),
    }
