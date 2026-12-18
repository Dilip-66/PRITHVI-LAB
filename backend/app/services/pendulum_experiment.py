"""Application workflow for the Simple Pendulum student investigation.

Only measured evidence is ever stored as an experimental measurement.
The theoretical period is computed at creation time from the configured
length and gravity and is kept strictly separate (``TheoryProvenance``).
Trial periods are always derived from the student's own measured time and
oscillation count — never from theory and never fabricated.

Revision convention: every evidence mutation persists an append-only
``ExperimentRevision`` snapshot of the *post-change* aggregate numbered
``previous + 1``, and the aggregate's ``revision_number`` is bumped to the
saved revision's number. ``Experiment.revision_number`` therefore always
equals the latest immutable revision. The creation state (revision 1) is
the baseline and is intentionally not duplicated as a revision.
"""

from dataclasses import replace
from datetime import datetime, timezone
from math import sqrt
from statistics import mean, stdev
from uuid import UUID, uuid4

from app.core.domain_errors import (
    ConflictError,
    InvalidStateTransitionError,
    NotFoundError,
    PermissionDeniedError,
)
from app.models.classroom import ClassroomGroup
from app.models.experiment import (
    Experiment,
    ExperimentStatus,
    PendulumConfiguration,
    PredictionEvidence,
    TheoryProvenance,
    TrialEvidence,
    TrialStatus,
)
from app.models.identity import Actor
from app.scientific_engine.pendulum.calculations import (
    calculate_frequency,
    calculate_period,
)
from app.scientific_engine.pendulum.comparison import (
    compare_pendulum_periods,
)
from app.scientific_engine.pendulum.experimental import (
    calculate_trial_period,
)
from app.services.authorization import is_active_group_member
from app.services.experiment_lifecycle import transition_experiment
from app.services.revision import create_experiment_revision

THEORY_ASSUMPTIONS = (
    "Small-angle approximation: sin(theta) ~ theta, most accurate "
    "below about 15 degrees of release.",
    "Massless, inextensible string.",
    "Negligible air resistance and friction at the pivot.",
    "The pendulum bob behaves as a point mass; length is measured to "
    "the centre of the bob.",
)

_MUTABLE_STATUSES = (
    ExperimentStatus.DRAFT,
    ExperimentStatus.IN_PROGRESS,
)


class PendulumExperimentService:
    """Manage student-owned Simple Pendulum investigation evidence."""

    def __init__(self, unit_of_work):
        self.uow = unit_of_work

    @staticmethod
    def _now() -> datetime:
        return datetime.now(timezone.utc)

    # ------------------------------------------------------------------ #
    # Authorization helpers                                               #
    # ------------------------------------------------------------------ #

    def _require_active_member(
        self,
        actor: Actor,
        group: ClassroomGroup | None,
    ) -> ClassroomGroup:
        if group is None:
            raise NotFoundError("The classroom group does not exist.")

        membership = self.uow.groups.get_membership(
            group.group_id,
            actor.actor_id,
        )

        if membership is None or not is_active_group_member(
            actor, group, membership
        ):
            raise PermissionDeniedError(
                "You must be an active member of this group to work on "
                "its experiments."
            )

        return group

    def _load_experiment_for_actor(
        self,
        experiment_id: UUID,
        actor: Actor,
        *,
        for_update: bool = False,
    ) -> tuple[Experiment, ClassroomGroup]:
        if for_update:
            experiment = self.uow.experiments.get_by_id_for_update(
                experiment_id
            )
        else:
            experiment = self.uow.experiments.get_by_id(experiment_id)

        if experiment is None:
            raise NotFoundError(
                f"Experiment {experiment_id} does not exist."
            )

        group = self._require_active_member(
            actor,
            self.uow.groups.get_by_id(experiment.group_id),
        )

        return experiment, group

    # ------------------------------------------------------------------ #
    # Shared persistence helpers                                          #
    # ------------------------------------------------------------------ #

    @staticmethod
    def _ensure_mutable(experiment: Experiment) -> None:
        if experiment.status not in _MUTABLE_STATUSES:
            raise ConflictError(
                f"This experiment is {experiment.status.value}; its "
                "evidence can no longer be changed."
            )

    def _advance_to_in_progress(
        self,
        experiment: Experiment,
        now: datetime,
    ) -> Experiment:
        if experiment.status is not ExperimentStatus.DRAFT:
            return experiment

        return replace(
            experiment,
            status=ExperimentStatus.IN_PROGRESS,
            updated_at=now,
        )

    def _record_revision(
        self,
        experiment: Experiment,
        actor: Actor,
        reason: str,
        now: datetime,
    ) -> Experiment:
        """Persist the post-change aggregate and its immutable revision."""
        revision = create_experiment_revision(
            experiment,
            actor.actor_id,
            reason,
            now,
        )
        experiment = replace(
            experiment,
            revision_number=revision.revision_number,
        )
        self.uow.experiments.save(experiment)
        self.uow.experiment_revisions.save_revision(revision)
        return experiment

    # ------------------------------------------------------------------ #
    # Commands                                                           #
    # ------------------------------------------------------------------ #

    def create_experiment(
        self,
        actor: Actor,
        group_id: UUID,
        *,
        title: str,
        length_m: float,
        gravity_m_s2: float,
        release_angle_deg: float,
        now: datetime | None = None,
    ) -> Experiment:
        created_at = now or self._now()

        group = self.uow.groups.get_by_id_for_update(group_id)
        self._require_active_member(actor, group)

        if not group.accepts_new_members():
            raise ConflictError(
                "This group is archived and no longer accepts "
                "experiments."
            )

        configuration = PendulumConfiguration(
            length_m=length_m,
            gravity_m_s2=gravity_m_s2,
            release_angle_deg=release_angle_deg,
        )

        theoretical_period_s = calculate_period(
            configuration.length_m,
            configuration.gravity_m_s2,
        )

        theory = TheoryProvenance(
            configuration=configuration,
            theoretical_period_s=theoretical_period_s,
            model_name="simple-pendulum",
            model_version="1.0",
            created_at=created_at,
            assumptions=THEORY_ASSUMPTIONS,
        )

        experiment = Experiment(
            experiment_id=uuid4(),
            group_id=group.group_id,
            title=title,
            configuration=configuration,
            created_at=created_at,
            updated_at=created_at,
            theory=theory,
            status=ExperimentStatus.DRAFT,
            revision_number=1,
        )

        self.uow.experiments.save(experiment)

        return experiment

    def save_prediction(
        self,
        experiment_id: UUID,
        actor: Actor,
        *,
        predicted_period_s: float | None,
        explanation: str | None,
        confidence: float | None,
        now: datetime | None = None,
    ) -> Experiment:
        moment = now or self._now()
        experiment, _ = self._load_experiment_for_actor(
            experiment_id,
            actor,
            for_update=True,
        )
        self._ensure_mutable(experiment)

        prediction = PredictionEvidence(
            submitted_at=moment,
            predicted_period_s=predicted_period_s,
            explanation=explanation,
            confidence=confidence,
        )

        experiment = replace(
            experiment,
            prediction=prediction,
            updated_at=moment,
        )
        experiment = self._advance_to_in_progress(experiment, moment)

        return self._record_revision(
            experiment,
            actor,
            "prediction_saved",
            moment,
        )

    def add_trial(
        self,
        experiment_id: UUID,
        actor: Actor,
        *,
        oscillations_count: int,
        measured_time_s: float,
        trial_number: int | None,
        observation_note: str | None,
        now: datetime | None = None,
    ) -> Experiment:
        moment = now or self._now()
        experiment, _ = self._load_experiment_for_actor(
            experiment_id,
            actor,
            for_update=True,
        )
        self._ensure_mutable(experiment)

        next_number = (
            trial_number
            if trial_number is not None
            else (
                max(
                    (trial.trial_number for trial in experiment.trials),
                    default=0,
                )
                + 1
            )
        )

        if any(
            trial.trial_number == next_number
            for trial in experiment.trials
        ):
            raise ConflictError(
                f"Trial {next_number} already exists. Physical trial "
                "measurements are never overwritten; record the next "
                "trial number instead."
            )

        calculated_period_s = calculate_trial_period(
            measured_time_s,
            oscillations_count,
        )

        trial = TrialEvidence(
            trial_number=next_number,
            entered_length=experiment.configuration.length_m,
            length_unit="m",
            entered_time=measured_time_s,
            time_unit="s",
            oscillations_count=oscillations_count,
            created_at=moment,
            calculated_period_s=calculated_period_s,
            status=TrialStatus.VALID,
            has_issue=observation_note is not None,
            issue_note=observation_note,
        )

        experiment = replace(
            experiment,
            trials=(*experiment.trials, trial),
            updated_at=moment,
        )
        experiment = self._advance_to_in_progress(experiment, moment)

        return self._record_revision(
            experiment,
            actor,
            f"trial_{next_number}_recorded",
            moment,
        )

    def record_simulation(
        self,
        experiment_id: UUID,
        actor: Actor,
        *,
        simulated_period_s: float,
        simulation_version: str,
        observations: tuple[float, ...] = (),
        now: datetime | None = None,
    ) -> Experiment:
        """Persist virtual (never physical) simulation provenance."""
        from app.models.experiment import SimulationProvenance

        moment = now or self._now()
        experiment, _ = self._load_experiment_for_actor(
            experiment_id,
            actor,
            for_update=True,
        )
        self._ensure_mutable(experiment)

        simulation = SimulationProvenance(
            configuration=experiment.configuration,
            simulated_period_s=simulated_period_s,
            simulation_version=simulation_version,
            created_at=moment,
            observations=observations,
        )

        experiment = replace(
            experiment,
            simulation=simulation,
            updated_at=moment,
        )
        experiment = self._advance_to_in_progress(experiment, moment)

        return self._record_revision(
            experiment,
            actor,
            "simulation_recorded",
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
            experiment_id,
            actor,
            for_update=True,
        )
        self._ensure_mutable(experiment)

        experiment = replace(
            experiment,
            explanation=explanation,
            updated_at=moment,
        )
        experiment = self._advance_to_in_progress(experiment, moment)

        return self._record_revision(
            experiment,
            actor,
            "explanation_saved",
            moment,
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
            experiment_id,
            actor,
            for_update=True,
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
        if experiment.prediction is None:
            missing.append("a committed prediction")

        valid_trials = [
            trial
            for trial in experiment.trials
            if trial.status is TrialStatus.VALID
        ]
        if not valid_trials:
            missing.append("at least one valid physical trial")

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
            experiment_id,
            actor,
        )
        return experiment

    def compute_results(
        self,
        experiment_id: UUID,
        actor: Actor,
    ) -> dict:
        experiment = self.get_experiment(experiment_id, actor)

        valid_periods = [
            trial.calculated_period_s
            for trial in experiment.trials
            if trial.status is TrialStatus.VALID
            and trial.calculated_period_s is not None
        ]

        if not valid_periods:
            raise ConflictError(
                "Results require at least one valid trial. Record a "
                "trial with the measured time for a known number of "
                "oscillations first."
            )

        theoretical_period_s = (
            experiment.theory.theoretical_period_s
            if experiment.theory is not None
            else calculate_period(
                experiment.configuration.length_m,
                experiment.configuration.gravity_m_s2,
            )
        )

        average_period_s = mean(valid_periods)
        frequency_hz = calculate_frequency(average_period_s)

        if len(valid_periods) >= 2:
            standard_deviation_s = stdev(valid_periods)
            standard_error_s = standard_deviation_s / sqrt(
                len(valid_periods)
            )
            relative_uncertainty_percent = (
                standard_error_s / average_period_s
            ) * 100
        else:
            standard_deviation_s = None
            standard_error_s = None
            relative_uncertainty_percent = None

        comparison = compare_pendulum_periods(
            theoretical_period_s,
            experimental_period_s=average_period_s,
        )
        experiment_comparison = comparison["comparisons"]["experiment"]

        prediction_absolute_error_s = None
        prediction_percentage_error_percent = None
        if (
            experiment.prediction is not None
            and experiment.prediction.predicted_period_s is not None
        ):
            prediction_absolute_error_s = abs(
                experiment.prediction.predicted_period_s
                - theoretical_period_s
            )
            prediction_percentage_error_percent = (
                prediction_absolute_error_s / theoretical_period_s
            ) * 100

        return {
            "experiment_id": experiment.experiment_id,
            "theoretical_period_s": theoretical_period_s,
            "number_of_trials": len(valid_periods),
            "trial_periods_s": valid_periods,
            "average_period_s": average_period_s,
            "frequency_hz": frequency_hz,
            "standard_deviation_s": standard_deviation_s,
            "standard_error_s": standard_error_s,
            "relative_uncertainty_percent": relative_uncertainty_percent,
            "absolute_difference_s": experiment_comparison[
                "absolute_difference_s"
            ],
            "percentage_error_percent": experiment_comparison[
                "percentage_error_percent"
            ],
            "prediction_absolute_error_s": prediction_absolute_error_s,
            "prediction_percentage_error_percent": (
                prediction_percentage_error_percent
            ),
        }
