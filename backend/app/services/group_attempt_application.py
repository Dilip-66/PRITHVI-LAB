"""Group attempt resolution and submission for investigations."""

from datetime import datetime, timezone
from uuid import UUID

from app.core.domain_errors import (
    ConflictError,
    InvalidStateTransitionError,
    NotFoundError,
    PermissionDeniedError,
)
from app.models.experiment import ExperimentStatus, ExperimentType
from app.models.identity import Actor
from app.models.investigation import InvestigationStatus
from app.services.measurement_experiment import MeasurementExperimentService
from app.services.calorimetry_experiment import CalorimetryExperimentService
from app.services.bisection_experiment import BisectionExperimentService
from app.services.pendulum_experiment import PendulumExperimentService


def _now() -> datetime:
    return datetime.now(timezone.utc)


class GroupAttemptApplicationService:
    """Create-or-get, submit and read group attempts."""

    def __init__(self, unit_of_work) -> None:
        self._unit_of_work = unit_of_work
        self._pendulum = PendulumExperimentService(unit_of_work)
        self._measurement = MeasurementExperimentService(unit_of_work)
        self._calorimetry = CalorimetryExperimentService(unit_of_work)
        self._bisection = BisectionExperimentService(unit_of_work)

    # -------------------------------------------------------- #
    # Authorization helpers
    # -------------------------------------------------------- #

    def _resolve_attempt_for_actor(
        self,
        attempt_id: UUID,
        actor: Actor,
        *,
        for_update: bool = False,
    ):
        """Load an experiment and check the caller's authority over it.

        The actor may be the group runner (scoped credential resolved in
        the request pipeline), a member of the owning group, or the
        teacher who owns the investigation session.
        """
        if for_update:
            experiment = self._unit_of_work.experiments.get_by_id_for_update(
                attempt_id
            )
        else:
            experiment = self._unit_of_work.experiments.get_by_id(attempt_id)

        if experiment is None:
            raise NotFoundError("The attempt does not exist.")

        # Teacher who owns the session: read access to everything;
        # write access only to nothing (submission/evidence edits are
        # group operations).
        session = self._unit_of_work.investigation.get_investigation_session(
            self._session_id_for_experiment(experiment)
        )

        if session is not None and session.owner_actor_id == actor.actor_id:
            return experiment, session, "teacher"

        # Otherwise the actor must be an active member of the attempt's
        # group (this covers the group runner and student members).
        group = self._unit_of_work.groups.get_by_id(experiment.group_id)
        membership = (
            self._unit_of_work.groups.get_membership(
                experiment.group_id,
                actor.actor_id,
            )
            if group is not None
            else None
        )
        from app.services.authorization import is_active_group_member

        if (
            group is None
            or membership is None
            or not is_active_group_member(actor, group, membership)
        ):
            raise PermissionDeniedError(
                "You do not have access to this attempt."
            )

        return experiment, session, "group"

    def _session_id_for_experiment(self, experiment) -> UUID:
        group = self._unit_of_work.groups.get_by_id(experiment.group_id)
        assert group is not None  # experiment FK guarantees the group
        return group.session_id

    # -------------------------------------------------------- #
    # Commands
    # -------------------------------------------------------- #

    def create_or_get(
        self,
        actor: Actor,
        *,
        group_id: UUID | None,
        title: str,
        length_m: float,
        gravity_m_s2: float,
        release_angle_deg: float,
        instrument: str | None = None,
        unit: str = "mm",
        zero_error_mm: float = 0.0,
        main_scale_division_mm: float = 1.0,
        vernier_divisions: int = 50,
        pitch_mm: float = 0.5,
        thimble_divisions: int = 50,
        max_range_mm: float | None = None,
        solution_mass_g: float | None = None,
        specific_heat_capacity_j_g_k: float | None = None,
        calorimeter_heat_capacity_j_k: float = 0.0,
        acid_concentration_mol_l: float | None = None,
        acid_volume_ml: float | None = None,
        base_concentration_mol_l: float | None = None,
        base_volume_ml: float | None = None,
    ) -> dict:
        """Create the group's pendulum attempt, or return the existing one.

        Group runners use this to start their workspace. A teacher owner
        may create on behalf of an active group in their session.
        """
        # Resolve the group: explicit group_id (teacher) or the runner's
        # own group (group credential actor).
        if group_id is None:
            membership = self._find_membership(actor)
            if membership is None:
                raise PermissionDeniedError(
                    "This workspace pass is not linked to a group."
                )
            group_id = membership.group_id

        group = self._unit_of_work.groups.get_by_id(group_id)
        if group is None:
            raise NotFoundError("The group does not exist.")

        session = self._unit_of_work.investigation.get_investigation_session(
            group.session_id
        )

        # Authorization: teacher owner of the session, or an active member
        # of the group (the runner) — mirroring _resolve_attempt_for_actor.
        is_owner_teacher = (
            actor.actor_type.value == "teacher"
            and session is not None
            and session.owner_actor_id == actor.actor_id
        )
        if not is_owner_teacher:
            membership = self._unit_of_work.groups.get_membership(
                group_id,
                actor.actor_id,
            )
            from app.services.authorization import is_active_group_member

            if membership is None or not is_active_group_member(
                actor, group, membership
            ):
                raise PermissionDeniedError(
                    "You do not have access to this group."
                )

        # Return the existing attempt when there is one; experiments are
        # never duplicated for a group within a session.
        assert session is not None
        existing = self._unit_of_work.investigation.get_latest_experiment_by_group(
            session.session_id,
            group_id,
        )
        if existing is not None:
            return {
                "attempt_id": existing.experiment_id,
                "session_id": session.session_id,
                "group_id": group_id,
                "created": False,
            }

        # Only a group runner may create its own attempt; a teacher owner
        # creating one here would record the teacher as its author. Use
        # the runner so defaults and revisions stay group-owned.
        runner_id = self._unit_of_work.investigation.get_runner_actor_id(
            group_id
        )
        create_actor = actor
        if is_owner_teacher:
            if runner_id is None:
                raise ConflictError(
                    "This group is not ready yet. Start the session first."
                )
            runner = self._unit_of_work.actors.get_by_id(runner_id)
            if runner is None or not runner.status.value == "active":
                raise ConflictError("The group workspace is not available.")
            create_actor = runner

        experiment = self._create_for_session(
            create_actor,
            group_id,
            session,
            title=title,
            length_m=length_m,
            gravity_m_s2=gravity_m_s2,
            release_angle_deg=release_angle_deg,
            instrument=instrument,
            unit=unit,
            zero_error_mm=zero_error_mm,
            main_scale_division_mm=main_scale_division_mm,
            vernier_divisions=vernier_divisions,
            pitch_mm=pitch_mm,
            thimble_divisions=thimble_divisions,
            max_range_mm=max_range_mm,
            solution_mass_g=solution_mass_g,
            specific_heat_capacity_j_g_k=specific_heat_capacity_j_g_k,
            calorimeter_heat_capacity_j_k=calorimeter_heat_capacity_j_k,
            acid_concentration_mol_l=acid_concentration_mol_l,
            acid_volume_ml=acid_volume_ml,
            base_concentration_mol_l=base_concentration_mol_l,
            base_volume_ml=base_volume_ml,
        )
        self._unit_of_work.investigation.record_audit_event(
            actor_id=actor.actor_id,
            session_id=session.session_id,
            classroom_id=session.classroom_id,
            action="attempt_created",
            details={
                "group_id": str(group_id),
                "experiment_id": str(experiment.experiment_id),
            },
            created_at=_now(),
        )
        return {
            "attempt_id": experiment.experiment_id,
            "session_id": session.session_id,
            "group_id": group_id,
            "created": True,
        }

    def _create_for_session(
        self,
        actor: Actor,
        group_id: UUID,
        session,
        *,
        title: str,
        length_m: float,
        gravity_m_s2: float,
        release_angle_deg: float,
        instrument: str | None,
        unit: str,
        zero_error_mm: float,
        main_scale_division_mm: float,
        vernier_divisions: int,
        pitch_mm: float,
        thimble_divisions: int,
        max_range_mm: float | None,
        solution_mass_g: float | None = None,
        specific_heat_capacity_j_g_k: float | None = None,
        calorimeter_heat_capacity_j_k: float = 0.0,
        acid_concentration_mol_l: float | None = None,
        acid_volume_ml: float | None = None,
        base_concentration_mol_l: float | None = None,
        base_volume_ml: float | None = None,
    ):
        """Create the experiment matching the investigation's experiment key."""
        if session.experiment_key in (
            ExperimentType.SOLUTION_CALORIMETRY.value,
            "solution-calorimetry",
            "solution-calorimetry-neutralization",
        ):
            return self._calorimetry.create_experiment(
                actor,
                group_id,
                title=title,
                solution_mass_g=solution_mass_g,
                specific_heat_capacity_j_g_k=specific_heat_capacity_j_g_k,
                calorimeter_heat_capacity_j_k=(
                    calorimeter_heat_capacity_j_k
                ),
                acid_concentration_mol_l=acid_concentration_mol_l,
                acid_volume_ml=acid_volume_ml,
                base_concentration_mol_l=base_concentration_mol_l,
                base_volume_ml=base_volume_ml,
            )

        if session.experiment_key in (
            ExperimentType.BISECTION_METHOD.value,
            "bisection-method",
            "bisection-method-root-convergence",
        ):
            return self._bisection.create_experiment(
                actor,
                group_id,
                title=title,
            )

        if session.experiment_key in (
            ExperimentType.VERNIER_CALIPER.value,
            ExperimentType.MICROMETER.value,
            "vernier-micrometer",
        ):
            resolved_instrument = instrument or (
                "micrometer"
                if session.experiment_key == ExperimentType.MICROMETER.value
                else "vernier_caliper"
            )
            return self._measurement.create_experiment(
                actor,
                group_id,
                title=title,
                instrument=resolved_instrument,
                unit=unit,
                zero_error_mm=zero_error_mm,
                main_scale_division_mm=main_scale_division_mm,
                vernier_divisions=vernier_divisions,
                pitch_mm=pitch_mm,
                thimble_divisions=thimble_divisions,
                max_range_mm=max_range_mm,
            )

        return self._pendulum.create_experiment(
            actor,
            group_id,
            title=title,
            length_m=length_m,
            gravity_m_s2=gravity_m_s2,
            release_angle_deg=release_angle_deg,
        )

    def _find_membership(self, actor: Actor):
        # The runner belongs to exactly one group per session; find it via
        # the caller's active memberships across sessions.
        # group memberships are listed per group, so resolve through the
        # runner marker instead: the actor IS the runner.
        # We locate the runner's group through the actors repository is
        # not enough; query by runner_actor_id instead.
        rows = self._runner_groups(actor.actor_id)
        if not rows:
            return None
        # If the actor is a runner in multiple sessions, prefer the one
        # belonging to an active session.
        for group_id, session_id in rows:
            session = self._unit_of_work.investigation.get_investigation_session(
                session_id
            )
            if session is not None and session.status is (
                InvestigationStatus.ACTIVE
            ):
                membership = self._unit_of_work.groups.get_membership(
                    group_id,
                    actor.actor_id,
                )
                return membership
        group_id, _ = rows[0]
        return self._unit_of_work.groups.get_membership(
            group_id,
            actor.actor_id,
        )

    def _runner_groups(self, actor_id: UUID):
        cursor = self._unit_of_work.connection.execute(
            """
            SELECT group_id, session_id
            FROM public.classroom_groups
            WHERE runner_actor_id = %s
              AND status = 'active'
            ORDER BY created_at DESC
            """,
            (actor_id,),
        )
        return [(row[0], row[1]) for row in cursor.fetchall()]

    def submit(
        self,
        actor: Actor,
        attempt_id: UUID,
        reason: str | None,
    ) -> tuple[dict, bool]:
        """Submit the attempt. Idempotent: a duplicate submit returns the
        already-submitted attempt instead of failing."""
        experiment, session, role = self._resolve_attempt_for_actor(
            attempt_id,
            actor,
            for_update=True,
        )

        if role == "teacher":
            raise PermissionDeniedError(
                "A teacher cannot submit on behalf of a group."
            )

        if session is None:
            raise NotFoundError("The session no longer exists.")

        if session.status is InvestigationStatus.CLOSED:
            raise ConflictError(
                "This investigation is closed; submissions are no longer accepted."
            )

        if session.status is InvestigationStatus.PAUSED:
            raise ConflictError(
                "This investigation is paused; the teacher must resume it "
                "before the group can submit."
            )

        if session.status is not InvestigationStatus.ACTIVE:
            raise ConflictError(
                "This investigation is not accepting submissions yet."
            )

        if experiment.status is ExperimentStatus.SUBMITTED:
            # Idempotent replay of a submission.
            return self._attempt_view(experiment, session), False

        if experiment.status is ExperimentStatus.REVIEWED:
            raise ConflictError("This attempt has been reviewed and is locked.")

        updated = self._submit_for_type(attempt_id, actor, reason)
        self._unit_of_work.investigation.record_audit_event(
            actor_id=actor.actor_id,
            session_id=session.session_id,
            classroom_id=session.classroom_id,
            action="attempt_submitted",
            details={
                "experiment_id": str(updated.experiment_id),
                "revision_number": updated.revision_number,
                "group_id": str(updated.group_id),
            },
            created_at=_now(),
        )
        return self._attempt_view(updated, session), True

    def _submit_for_type(self, attempt_id: UUID, actor: Actor, reason: str | None):
        experiment = self._unit_of_work.experiments.get_by_id(attempt_id)
        if experiment is not None:
            if experiment.experiment_type.is_calorimetry:
                return self._calorimetry.submit_experiment(
                    attempt_id,
                    actor,
                    reason=reason or "submitted_for_review",
                )
            if experiment.experiment_type.is_bisection:
                return self._bisection.submit_experiment(
                    attempt_id,
                    actor,
                    reason=reason or "submitted_for_review",
                )
            if experiment.experiment_type.is_precision_measurement:
                return self._measurement.submit_experiment(
                    attempt_id,
                    actor,
                    reason=reason or "submitted_for_review",
                )
        return self._pendulum.submit_experiment(
            attempt_id,
            actor,
            reason=reason or "submitted_for_review",
        )

    def _attempt_view(self, experiment, session) -> dict:
        base = {
            "attempt_id": experiment.experiment_id,
            "session_id": session.session_id,
            "group_id": experiment.group_id,
            "title": experiment.title,
            "experiment_type": experiment.experiment_type.value,
            "status": experiment.status.value,
            "revision_number": experiment.revision_number,
            "explanation": experiment.explanation,
            "updated_at": experiment.updated_at.isoformat(),
        }

        if experiment.experiment_type.is_calorimetry:
            from app.scientific_engine.calorimetry import (
                limiting_reagent as _limiting_reagent,
                moles_from_concentration as _moles_from_concentration,
            )

            configuration = experiment.calorimetry_configuration
            prediction = experiment.calorimetry_prediction
            calorimetry_configuration = None
            if configuration is not None:
                acid_mol = _moles_from_concentration(
                    configuration.acid_concentration_mol_l,
                    configuration.acid_volume_ml,
                )
                base_mol = _moles_from_concentration(
                    configuration.base_concentration_mol_l,
                    configuration.base_volume_ml,
                )
                reagent = _limiting_reagent(acid_mol, base_mol)
                calorimetry_configuration = {
                    "solution_mass_g": configuration.solution_mass_g,
                    "specific_heat_capacity_j_g_k": (
                        configuration.specific_heat_capacity_j_g_k
                    ),
                    "calorimeter_heat_capacity_j_k": (
                        configuration.calorimeter_heat_capacity_j_k
                    ),
                    "acid_concentration_mol_l": (
                        configuration.acid_concentration_mol_l
                    ),
                    "acid_volume_ml": configuration.acid_volume_ml,
                    "base_concentration_mol_l": (
                        configuration.base_concentration_mol_l
                    ),
                    "base_volume_ml": configuration.base_volume_ml,
                    "acid_mol": float(reagent["acid_mol"]),
                    "base_mol": float(reagent["base_mol"]),
                    "limiting_reagent": reagent["limiting_reagent"],
                    "moles_neutralized_mol": float(
                        reagent["moles_neutralized_mol"]
                    ),
                }
            return {
                **base,
                "configuration": None,
                "measurement_configuration": None,
                "measurement_readings": [],
                "measurement_prediction": None,
                "calorimetry_configuration": calorimetry_configuration,
                "calorimetry_prediction": (
                    {
                        "submitted_at": prediction.submitted_at.isoformat(),
                        "predicted_molar_enthalpy_kj_mol": (
                            prediction.predicted_molar_enthalpy_kj_mol
                        ),
                        "explanation": prediction.explanation,
                        "confidence": prediction.confidence,
                    }
                    if prediction is not None
                    else None
                ),
                "calorimetry_observations": [
                    {
                        "trial_number": observation.trial_number,
                        "initial_temperature_c": (
                            observation.initial_temperature_c
                        ),
                        "final_temperature_c": (
                            observation.final_temperature_c
                        ),
                        "delta_t_c": (
                            observation.final_temperature_c
                            - observation.initial_temperature_c
                        ),
                        "status": observation.status.value,
                        "note": observation.note,
                        "created_at": observation.created_at.isoformat(),
                    }
                    for observation in experiment.calorimetry_observations
                ],
                "prediction": None,
                "theory": None,
                "simulation": None,
                "trials": [],
            }

        if experiment.experiment_type.is_bisection:
            configuration = experiment.bisection_configuration
            prediction = experiment.bisection_prediction
            result = experiment.bisection_result
            return {
                **base,
                "configuration": None,
                "measurement_configuration": None,
                "measurement_readings": [],
                "measurement_prediction": None,
                "calorimetry_configuration": None,
                "calorimetry_prediction": None,
                "calorimetry_observations": [],
                "bisection_configuration": (
                    {
                        "expression": configuration.expression,
                        "lower_bound": configuration.lower_bound,
                        "upper_bound": configuration.upper_bound,
                        "tolerance": configuration.tolerance,
                        "max_iterations": configuration.max_iterations,
                    }
                    if configuration is not None
                    else None
                ),
                "bisection_prediction": (
                    {
                        "submitted_at": prediction.submitted_at.isoformat(),
                        "predicted_root": prediction.predicted_root,
                        "explanation": prediction.explanation,
                        "confidence": prediction.confidence,
                    }
                    if prediction is not None
                    else None
                ),
                "bisection_result": (
                    {
                        "root": result.root,
                        "residual": result.residual,
                        "absolute_residual": result.absolute_residual,
                        "converged": result.converged,
                        "convergence_status": result.convergence_status,
                        "termination_reason": result.termination_reason,
                        "iterations": [
                            {
                                "iteration": item.iteration,
                                "left_endpoint": item.left_endpoint,
                                "right_endpoint": item.right_endpoint,
                                "midpoint": item.midpoint,
                                "f_left": item.f_left,
                                "f_right": item.f_right,
                                "f_mid": item.f_mid,
                                "interval_width": item.interval_width,
                                "error_estimate": item.error_estimate,
                            }
                            for item in result.iterations
                        ],
                        "final_lower": result.final_lower,
                        "final_upper": result.final_upper,
                        "final_interval_width": result.final_interval_width,
                        "error_estimate": result.error_estimate,
                    }
                    if result is not None
                    else None
                ),
                "prediction": None,
                "theory": None,
                "simulation": None,
                "trials": [],
            }

        if experiment.experiment_type.is_precision_measurement:
            configuration = experiment.measurement_configuration
            prediction = experiment.measurement_prediction
            return {
                **base,
                "configuration": None,
                "measurement_configuration": (
                    {
                        "instrument": configuration.instrument.value,
                        "unit": configuration.unit,
                        "zero_error_mm": configuration.zero_error_mm,
                        "zero_correction_mm": configuration.zero_correction_mm,
                        "least_count_mm": configuration.least_count_mm,
                        "main_scale_division_mm": configuration.main_scale_division_mm,
                        "vernier_divisions": configuration.vernier_divisions,
                        "pitch_mm": configuration.pitch_mm,
                        "thimble_divisions": configuration.thimble_divisions,
                        "max_range_mm": configuration.max_range_mm,
                    }
                    if configuration is not None
                    else None
                ),
                "trials": [],
                "measurement_readings": [
                    {
                        "trial_number": reading.trial_number,
                        "main_scale_reading_mm": reading.main_scale_reading_mm,
                        "scale_division": reading.scale_division,
                        "observed_mm": reading.observed_mm,
                        "zero_error_mm": reading.zero_error_mm,
                        "corrected_mm": reading.corrected_mm,
                        "status": reading.status.value,
                        "note": reading.note,
                        "created_at": reading.created_at.isoformat(),
                    }
                    for reading in experiment.measurement_readings
                ],
                "measurement_prediction": (
                    {
                        "submitted_at": prediction.submitted_at.isoformat(),
                        "predicted_value_mm": prediction.predicted_value_mm,
                        "explanation": prediction.explanation,
                        "confidence": prediction.confidence,
                    }
                    if prediction is not None
                    else None
                ),
                "prediction": None,
                "theory": None,
                "simulation": None,
            }

        configuration = experiment.configuration
        if configuration is None:
            raise ConflictError(
                "This pendulum experiment has no configuration."
            )
        return {
            **base,
            "configuration": {
                "length_m": configuration.length_m,
                "gravity_m_s2": configuration.gravity_m_s2,
                "release_angle_deg": configuration.release_angle_deg,
            },
            "trials": [
                {
                    "trial_number": trial.trial_number,
                    "entered_length": trial.entered_length,
                    "length_unit": trial.length_unit,
                    "entered_time": trial.entered_time,
                    "time_unit": trial.time_unit,
                    "oscillations_count": trial.oscillations_count,
                    "calculated_period_s": trial.calculated_period_s,
                    "status": trial.status.value,
                    "has_issue": trial.has_issue,
                    "issue_note": trial.issue_note,
                    "created_at": trial.created_at.isoformat(),
                }
                for trial in experiment.trials
            ],
            "prediction": (
                {
                    "submitted_at": experiment.prediction.submitted_at.isoformat(),
                    "predicted_period_s": experiment.prediction.predicted_period_s,
                    "explanation": experiment.prediction.explanation,
                    "confidence": experiment.prediction.confidence,
                }
                if experiment.prediction is not None
                else None
            ),
            "theory": (
                {
                    "theoretical_period_s": experiment.theory.theoretical_period_s,
                    "model_name": experiment.theory.model_name,
                    "model_version": experiment.theory.model_version,
                    "assumptions": list(experiment.theory.assumptions),
                }
                if experiment.theory is not None
                else None
            ),
            "simulation": (
                {
                    "simulated_period_s": experiment.simulation.simulated_period_s,
                    "simulation_version": experiment.simulation.simulation_version,
                    "observations": list(experiment.simulation.observations),
                    "created_at": experiment.simulation.created_at.isoformat(),
                }
                if experiment.simulation is not None
                else None
            ),
        }

    def get_attempt(self, actor: Actor, attempt_id: UUID) -> dict:
        experiment, session, _role = self._resolve_attempt_for_actor(
            attempt_id,
            actor,
        )
        assert session is not None
        return self._attempt_view(experiment, session)
