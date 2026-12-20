"""Teacher review queue, evidence and decisions.

Decisions are explicit, auditable and pinned to the exact revision the
teacher reviewed. AI never makes or suggests these decisions.
"""

from datetime import datetime, timezone
from statistics import mean, stdev
from uuid import UUID, uuid4

from app.core.domain_errors import (
    ConflictError,
    NotFoundError,
    PermissionDeniedError,
)
from app.models.classroom import GroupStatus
from app.models.experiment import ExperimentStatus
from app.models.identity import Actor
from app.models.review import ReviewDecision, TeacherReview
from app.services.experiment_application import ExperimentApplicationService
from app.services.investigation_support import (
    group_member_views,
    require_teacher,
)
from app.scientific_engine.pendulum.comparison import (
    compare_pendulum_periods,
)


def _now() -> datetime:
    return datetime.now(timezone.utc)


_DECISION_TO_LIFECYCLE = {
    ReviewDecision.ACCEPTED: ExperimentStatus.REVIEWED,
    ReviewDecision.REJECTED: ExperimentStatus.REVIEWED,
    ReviewDecision.RETURNED_FOR_CORRECTION: ExperimentStatus.IN_PROGRESS,
    ReviewDecision.APPROVED: ExperimentStatus.REVIEWED,
    ReviewDecision.NEEDS_REVISION: ExperimentStatus.IN_PROGRESS,
    ReviewDecision.FEEDBACK_ONLY: None,  # no lifecycle change
}


class TeacherReviewApplicationService:
    """Queue, inspect and decide on submitted attempts."""

    def __init__(self, unit_of_work) -> None:
        self._unit_of_work = unit_of_work

    # -------------------------------------------------------- #
    # Queue
    # -------------------------------------------------------- #

    def get_queue(self, actor: Actor) -> list[dict]:
        require_teacher(actor)

        sessions = self._unit_of_work.investigation.list_sessions_by_owner(
            actor.actor_id
        )
        queue: list[dict] = []
        for session in sessions:
            classroom_name = self._classroom_name(session)
            experiments = self._unit_of_work.investigation.list_experiments_by_session(
                session.session_id
            )
            for experiment in experiments:
                if experiment.status not in (
                    ExperimentStatus.SUBMITTED,
                    ExperimentStatus.REVIEWED,
                ):
                    continue
                group = self._unit_of_work.groups.get_by_id(experiment.group_id)
                group_name = group.name if group else "Unknown group"
                latest = self._latest_review(experiment.experiment_id)
                queue.append(
                    {
                        "experiment_id": experiment.experiment_id,
                        "session_id": session.session_id,
                        "session_title": session.title,
                        "classroom_name": classroom_name,
                        "group_id": experiment.group_id,
                        "group_name": group_name,
                        "submitted_at": experiment.updated_at,
                        "revision_number": experiment.revision_number,
                        "attempt_status": experiment.status.value,
                        "latest_decision": (
                            latest.decision.value if latest else None
                        ),
                    }
                )

        # Submitted first, then most recently updated.
        queue.sort(
            key=lambda item: (
                0 if item["attempt_status"] == "submitted" else 1,
                -(item["submitted_at"].timestamp() if item["submitted_at"] else 0),
            ),
        )
        return queue

    def get_history(self, actor: Actor) -> list[dict]:
        queue = self.get_queue(actor)
        return [
            item for item in queue if item["attempt_status"] == "reviewed"
        ]

    # -------------------------------------------------------- #
    # Detail
    # -------------------------------------------------------- #

    def get_detail(self, actor: Actor, attempt_id: UUID) -> dict:
        require_teacher(actor)
        experiment, session, group = self._load_owned_experiment(
            actor,
            attempt_id,
        )

        reviews = self._reviews(experiment.experiment_id)
        revisions = self._revisions(experiment.experiment_id)

        members = group_member_views(
            self._unit_of_work,
            group,
            {
                assignment.actor_id: assignment.role.value
                for assignment in self._unit_of_work.investigation.list_role_assignments(
                    session.session_id,
                    group_id=group.group_id,
                )
            },
        )
        members = [
            member.model_dump(mode="json")
            for member in members
            if member.actor_id != self._runner_id(group.group_id)
        ]

        return {
            "experiment_id": experiment.experiment_id,
            "session_id": session.session_id,
            "session_title": session.title,
            "classroom_name": self._classroom_name(session),
            "group_id": group.group_id,
            "group_name": group.name,
            "members": members,
            "revision_number": experiment.revision_number,
            "attempt_status": experiment.status.value,
            "submitted_at": (
                experiment.updated_at
                if experiment.status
                in (ExperimentStatus.SUBMITTED, ExperimentStatus.REVIEWED)
                else None
            ),
            "explanation": experiment.explanation,
            "experiment_type": experiment.experiment_type.value,
            "measurement": _measurement_view(experiment),
            "calorimetry": _calorimetry_view(experiment),
            "bisection": _bisection_view(experiment),
            "prediction": _prediction_view(experiment),
            "theory": _theory_view(experiment),
            "simulation": _simulation_view(experiment),
            "trials": _trial_views(experiment),
            "results": self._results_view(experiment),
            "revisions": revisions,
            "reviews": reviews,
        }

    # -------------------------------------------------------- #
    # Decisions
    # -------------------------------------------------------- #

    def record_decision(
        self,
        actor: Actor,
        attempt_id: UUID,
        *,
        decision: str,
        feedback: str,
        expected_revision_number: int | None,
    ) -> dict:
        require_teacher(actor)
        experiment, session, group = self._load_owned_experiment(
            actor,
            attempt_id,
            for_update=True,
        )

        try:
            parsed_decision = ReviewDecision(decision)
        except ValueError:
            raise ConflictError("Unsupported review decision.") from None

        if (
            expected_revision_number is not None
            and expected_revision_number != experiment.revision_number
        ):
            raise ConflictError(
                f"This attempt moved to revision {experiment.revision_number} "
                "while you were reviewing. Reload before deciding."
            )

        if experiment.status not in (
            ExperimentStatus.SUBMITTED,
            ExperimentStatus.REVIEWED,
        ):
            raise ConflictError(
                "Only submitted attempts can be reviewed."
            )

        feedback = feedback.strip()
        if not feedback:
            raise ConflictError("Feedback is required for every decision.")

        reviewed_revision = experiment.revision_number
        lifecycle_target = _DECISION_TO_LIFECYCLE[parsed_decision]

        now = _now()
        review = TeacherReview(
            review_id=uuid4(),
            experiment_id=experiment.experiment_id,
            reviewer_actor_id=actor.actor_id,
            decision=parsed_decision,
            feedback=feedback,
            created_at=now,
            reviewed_revision_number=reviewed_revision,
        )
        self._unit_of_work.teacher_reviews.save(review)

        updated_experiment = experiment
        if lifecycle_target is not None:
            lifecycle = ExperimentApplicationService(self._unit_of_work)
            updated_experiment = lifecycle.transition_experiment_status(
                experiment.experiment_id,
                lifecycle_target,
                now,
                expected_revision_number=reviewed_revision,
                created_by_actor_id=actor.actor_id,
                reason=f"teacher_review_{parsed_decision.value}",
            )

        action = {
            ReviewDecision.ACCEPTED: "attempt_accepted",
            ReviewDecision.RETURNED_FOR_CORRECTION: "attempt_returned_for_correction",
            ReviewDecision.REJECTED: "attempt_rejected",
            ReviewDecision.APPROVED: "attempt_accepted",
            ReviewDecision.NEEDS_REVISION: "attempt_returned_for_correction",
            ReviewDecision.FEEDBACK_ONLY: "attempt_reviewed_feedback_only",
        }[parsed_decision]

        self._unit_of_work.investigation.record_audit_event(
            actor_id=actor.actor_id,
            session_id=session.session_id,
            classroom_id=session.classroom_id,
            action=action,
            details={
                "experiment_id": str(experiment.experiment_id),
                "group_id": str(group.group_id),
                "decision": parsed_decision.value,
                "reviewed_revision_number": reviewed_revision,
            },
            created_at=now,
        )

        return {
            "review_id": review.review_id,
            "experiment_id": review.experiment_id,
            "decision": review.decision.value,
            "feedback": review.feedback,
            "reviewed_revision_number": review.reviewed_revision_number,
            "created_at": review.created_at,
            "attempt_status": updated_experiment.status.value,
        }

    # -------------------------------------------------------- #
    # Result aggregation for classroom results
    # -------------------------------------------------------- #

    def session_results(self, actor: Actor, session_id: UUID) -> dict:
        require_teacher(actor)
        session = self._unit_of_work.investigation.get_investigation_session(
            session_id,
            for_update=False,
        )
        if session is None:
            raise NotFoundError("The investigation session does not exist.")
        if session.owner_actor_id != actor.actor_id:
            raise PermissionDeniedError(
                "You do not have access to this investigation."
            )

        groups = [
            group
            for group in self._unit_of_work.groups.list_by_session(session_id)
            if group.status is GroupStatus.ACTIVE
        ]
        experiments = {
            experiment.group_id: experiment
            for experiment in (
                self._unit_of_work.investigation.list_experiments_by_session(
                    session_id
                )
            )
        }

        rows: list[dict] = []
        accepted = returned = rejected = pending = 0
        started = submitted = 0

        for group in groups:
            experiment = experiments.get(group.group_id)
            attempt_status = experiment.status.value if experiment else "not_started"
            if experiment is not None:
                started += 1
            if experiment and experiment.status in (
                ExperimentStatus.SUBMITTED,
                ExperimentStatus.REVIEWED,
            ):
                submitted += 1

            latest = (
                self._latest_review(experiment.experiment_id)
                if experiment is not None
                else None
            )
            decision = latest.decision.value if latest else None
            if decision in ("accepted", "approved"):
                accepted += 1
            elif decision in ("returned_for_correction", "needs_revision"):
                returned += 1
            elif decision == "rejected":
                rejected += 1
            elif attempt_status == "submitted":
                pending += 1

            rows.append(
                {
                    "group_id": group.group_id,
                    "group_name": group.name,
                    "attempt_id": experiment.experiment_id if experiment else None,
                    "attempt_status": attempt_status,
                    "predicted_period_s": (
                        experiment.prediction.predicted_period_s
                        if experiment and experiment.prediction
                        else (
                            experiment.measurement_prediction.predicted_value_mm
                            if experiment
                            and experiment.experiment_type.is_precision_measurement
                            and experiment.measurement_prediction
                            else None
                        )
                    ),
                    "predicted_molar_enthalpy_kj_mol": (
                        experiment.calorimetry_prediction
                        .predicted_molar_enthalpy_kj_mol
                        if experiment
                        and experiment.calorimetry_prediction
                        else None
                    ),
                    "theoretical_period_s": (
                        experiment.theory.theoretical_period_s
                        if experiment and experiment.theory
                        else None
                    ),
                    "average_period_s": (
                        _measurement_mean(experiment)
                        if experiment
                        and experiment.experiment_type.is_precision_measurement
                        else _average_period(experiment)
                    ),
                    "mean_molar_enthalpy_kj_mol": (
                        (_calorimetry_results(experiment) or {}).get(
                            "mean_molar_enthalpy_kj_mol"
                        )
                    ),
                    "trial_count": (
                        len(experiment.measurement_readings)
                        if experiment
                        and experiment.experiment_type.is_precision_measurement
                        else (
                            len(experiment.calorimetry_observations)
                            if experiment
                            and experiment.experiment_type.is_calorimetry
                            else (len(experiment.trials) if experiment else 0)
                        )
                    ),
                    "percentage_error_percent": _percentage_error(experiment),
                    "prediction_percentage_error_percent": (
                        _prediction_error(experiment)
                    ),
                    "explanation_saved": bool(experiment.explanation)
                    if experiment
                    else False,
                    "review_decision": decision,
                    "reviewed_revision_number": (
                        latest.reviewed_revision_number if latest else None
                    ),
                }
            )

        return {
            "session_id": session.session_id,
            "title": session.title,
            "classroom_name": self._classroom_name(session),
            "experiment_key": session.experiment_key,
            "experiment_version": session.experiment_version,
            "access_mode": session.access_mode.value,
            "status": session.status.value,
            "started_at": session.started_at,
            "closed_at": session.closed_at,
            "total_groups": len(groups),
            "started_groups": started,
            "submitted_groups": submitted,
            "accepted_groups": accepted,
            "returned_groups": returned,
            "rejected_groups": rejected,
            "pending_reviews": pending,
            "groups": rows,
        }

    # -------------------------------------------------------- #
    # Internals
    # -------------------------------------------------------- #

    def _load_owned_experiment(
        self,
        actor: Actor,
        experiment_id: UUID,
        for_update: bool = False,
    ):
        if for_update:
            experiment = self._unit_of_work.experiments.get_by_id_for_update(
                experiment_id
            )
        else:
            experiment = self._unit_of_work.experiments.get_by_id(experiment_id)

        if experiment is None:
            raise NotFoundError("The attempt does not exist.")

        group = self._unit_of_work.groups.get_by_id(experiment.group_id)
        if group is None:
            raise NotFoundError("The attempt's group no longer exists.")

        session = self._unit_of_work.investigation.get_investigation_session(
            group.session_id
        )
        if session is None or session.owner_actor_id != actor.actor_id:
            raise PermissionDeniedError(
                "You do not have access to this attempt."
            )

        return experiment, session, group

    def _classroom_name(self, session) -> str | None:
        if session.classroom_id is None:
            return None
        classroom = self._unit_of_work.investigation.get_classroom_by_id(
            session.classroom_id
        )
        return classroom.name if classroom else None

    def _runner_id(self, group_id: UUID):
        return self._unit_of_work.investigation.get_runner_actor_id(group_id)

    def _latest_review(self, experiment_id: UUID):
        reviews = self._unit_of_work.teacher_reviews.list_by_experiment(
            experiment_id
        )
        return reviews[0] if reviews else None

    def _reviews(self, experiment_id: UUID) -> list[dict]:
        reviews = self._unit_of_work.teacher_reviews.list_by_experiment(
            experiment_id
        )
        return [
            {
                "review_id": str(review.review_id),
                "decision": review.decision.value,
                "feedback": review.feedback,
                "reviewed_revision_number": review.reviewed_revision_number,
                "reviewer_actor_id": str(review.reviewer_actor_id),
                "created_at": review.created_at.isoformat(),
            }
            for review in reviews
        ]

    def _revisions(self, experiment_id: UUID) -> list[dict]:
        revisions = self._revision_records(experiment_id)
        return [
            {
                "revision_id": str(revision.revision_id),
                "revision_number": revision.revision_number,
                "reason": revision.reason,
                "created_at": revision.created_at.isoformat(),
            }
            for revision in revisions
        ]

    def _revision_records(self, experiment_id: UUID):
        cursor = self._unit_of_work.connection.execute(
            """
            SELECT
                revision_id,
                experiment_id,
                revision_number,
                snapshot,
                created_by_actor_id,
                reason,
                created_at
            FROM public.experiment_revisions
            WHERE experiment_id = %s
            ORDER BY revision_number DESC
            """,
            (experiment_id,),
        )
        from app.persistence.experiment_serializers import revision_from_record

        return tuple(
            revision_from_record(
                {
                    "revision_id": row[0],
                    "experiment_id": row[1],
                    "revision_number": row[2],
                    "snapshot": row[3],
                    "created_by_actor_id": row[4],
                    "reason": row[5],
                    "created_at": row[6],
                }
            )
            for row in cursor.fetchall()
        )

    def _results_view(self, experiment) -> dict | None:
        if experiment.experiment_type.is_calorimetry:
            from app.services.calorimetry_experiment import (
                derive_calorimetry_results,
            )

            return derive_calorimetry_results(experiment)
        if experiment.experiment_type.is_bisection:
            result = experiment.bisection_result
            prediction = experiment.bisection_prediction
            if result is None:
                return None
            prediction_error = (
                abs(prediction.predicted_root - result.root)
                if prediction is not None
                else None
            )
            return {
                "root": result.root,
                "residual": result.residual,
                "absolute_residual": result.absolute_residual,
                "converged": result.converged,
                "convergence_status": result.convergence_status,
                "termination_reason": result.termination_reason,
                "iterations_used": len(result.iterations),
                "error_estimate": result.error_estimate,
                "final_interval_width": result.final_interval_width,
                "prediction_absolute_error": prediction_error,
            }
        if experiment.experiment_type.is_precision_measurement:
            return _measurement_results(experiment)
        stats = _evidence_stats(experiment)
        if stats is None:
            return None
        return {
            "number_of_trials": stats["number_of_trials"],
            "trial_periods_s": stats["trial_periods_s"],
            "average_period_s": stats["average_period_s"],
            "standard_deviation_s": stats["standard_deviation_s"],
            "comparison": stats["comparison"],
        }


# ------------------------------------------------------------------ #
# Module-level evidence helpers
# ------------------------------------------------------------------ #


def _measurement_view(experiment) -> dict | None:
    """Preserved raw readings plus derived values for teacher review."""
    if not experiment.experiment_type.is_precision_measurement:
        return None

    configuration = experiment.measurement_configuration
    prediction = experiment.measurement_prediction
    return {
        "configuration": (
            {
                "instrument": configuration.instrument.value,
                "unit": configuration.unit,
                "least_count_mm": configuration.least_count_mm,
                "zero_error_mm": configuration.zero_error_mm,
                "zero_correction_mm": configuration.zero_correction_mm,
                "main_scale_division_mm": configuration.main_scale_division_mm,
                "vernier_divisions": configuration.vernier_divisions,
                "pitch_mm": configuration.pitch_mm,
                "thimble_divisions": configuration.thimble_divisions,
            }
            if configuration is not None
            else None
        ),
        "prediction": (
            {
                "submitted_at": prediction.submitted_at.isoformat(),
                "predicted_value_mm": prediction.predicted_value_mm,
                "explanation": prediction.explanation,
                "confidence": prediction.confidence,
            }
            if prediction is not None
            else None
        ),
        "readings": [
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
            for reading in sorted(
                experiment.measurement_readings,
                key=lambda reading: reading.trial_number,
            )
        ],
    }


def _calorimetry_view(experiment) -> dict | None:
    """Preserved temperatures plus derived heats for teacher review."""
    if not experiment.experiment_type.is_calorimetry:
        return None

    from app.scientific_engine.calorimetry import (
        limiting_reagent,
        moles_from_concentration,
    )

    configuration = experiment.calorimetry_configuration
    prediction = experiment.calorimetry_prediction
    configuration_view = None
    if configuration is not None:
        acid_mol = moles_from_concentration(
            configuration.acid_concentration_mol_l,
            configuration.acid_volume_ml,
        )
        base_mol = moles_from_concentration(
            configuration.base_concentration_mol_l,
            configuration.base_volume_ml,
        )
        reagent = limiting_reagent(acid_mol, base_mol)
        configuration_view = {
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
        "configuration": configuration_view,
        "prediction": (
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
        "observations": [
            {
                "trial_number": observation.trial_number,
                "initial_temperature_c": observation.initial_temperature_c,
                "final_temperature_c": observation.final_temperature_c,
                "delta_t_c": (
                    observation.final_temperature_c
                    - observation.initial_temperature_c
                ),
                "status": observation.status.value,
                "note": observation.note,
                "created_at": observation.created_at.isoformat(),
            }
            for observation in sorted(
                experiment.calorimetry_observations,
                key=lambda item: item.trial_number,
            )
        ],
        "results": _calorimetry_results(experiment),
    }


def _calorimetry_results(experiment) -> dict | None:
    from app.services.calorimetry_experiment import (
        derive_calorimetry_results,
    )

    return derive_calorimetry_results(experiment)


def _bisection_view(experiment) -> dict | None:
    """Preserved bracket, prediction and run trace for teacher review."""
    if not experiment.experiment_type.is_bisection:
        return None

    configuration = experiment.bisection_configuration
    prediction = experiment.bisection_prediction
    result = experiment.bisection_result

    return {
        "configuration": (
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
        "prediction": (
            {
                "submitted_at": prediction.submitted_at.isoformat(),
                "predicted_root": prediction.predicted_root,
                "explanation": prediction.explanation,
                "confidence": prediction.confidence,
            }
            if prediction is not None
            else None
        ),
        "result": (
            {
                "root": result.root,
                "residual": result.residual,
                "absolute_residual": result.absolute_residual,
                "converged": result.converged,
                "convergence_status": result.convergence_status,
                "termination_reason": result.termination_reason,
                "iterations": [
                    {
                        "iteration": row.iteration,
                        "left_endpoint": row.left_endpoint,
                        "right_endpoint": row.right_endpoint,
                        "midpoint": row.midpoint,
                        "f_left": row.f_left,
                        "f_right": row.f_right,
                        "f_mid": row.f_mid,
                        "interval_width": row.interval_width,
                        "error_estimate": row.error_estimate,
                    }
                    for row in result.iterations
                ],
                "final_lower": result.final_lower,
                "final_upper": result.final_upper,
                "final_interval_width": result.final_interval_width,
                "error_estimate": result.error_estimate,
            }
            if result is not None
            else None
        ),
    }


def _measurement_mean(experiment) -> float | None:
    """Mean corrected reading, or None when nothing has been recorded."""
    corrected = [
        reading.corrected_mm
        for reading in experiment.measurement_readings
        if reading.status.value == "valid"
    ]
    if not corrected:
        return None
    return sum(corrected) / len(corrected)


def _measurement_results(experiment) -> dict | None:
    """Mean, spread and uncertainty from the preserved corrected readings."""
    from app.scientific_engine.measurement import summarize_readings

    configuration = experiment.measurement_configuration
    corrected = [
        reading.corrected_mm
        for reading in experiment.measurement_readings
        if reading.status.value == "valid"
    ]
    if configuration is None or not corrected:
        return None

    summary = summarize_readings(
        corrected, resolution_mm=configuration.least_count_mm
    )
    predicted = (
        experiment.measurement_prediction.predicted_value_mm
        if experiment.measurement_prediction is not None
        else None
    )
    mean_corrected = float(summary["mean_mm"])
    return {
        "instrument": configuration.instrument.value,
        "least_count_mm": configuration.least_count_mm,
        "zero_error_mm": configuration.zero_error_mm,
        "zero_correction_mm": configuration.zero_correction_mm,
        "number_of_readings": summary["count"],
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
        "prediction_absolute_error_mm": (
            abs(mean_corrected - predicted)
            if predicted is not None
            else None
        ),
    }


def _prediction_view(experiment):
    if experiment.prediction is None:
        return None
    return {
        "submitted_at": experiment.prediction.submitted_at.isoformat(),
        "predicted_period_s": experiment.prediction.predicted_period_s,
        "explanation": experiment.prediction.explanation,
        "confidence": experiment.prediction.confidence,
    }


def _theory_view(experiment):
    if experiment.theory is None:
        return None
    return {
        "theoretical_period_s": experiment.theory.theoretical_period_s,
        "model_name": experiment.theory.model_name,
        "model_version": experiment.theory.model_version,
        "assumptions": list(experiment.theory.assumptions),
    }


def _simulation_view(experiment):
    if experiment.simulation is None:
        return None
    return {
        "simulated_period_s": experiment.simulation.simulated_period_s,
        "simulation_version": experiment.simulation.simulation_version,
        "observations": list(experiment.simulation.observations),
        "created_at": experiment.simulation.created_at.isoformat(),
    }


def _trial_views(experiment):
    return [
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
        for trial in sorted(
            experiment.trials,
            key=lambda trial: trial.trial_number,
        )
    ]


def _evidence_stats(experiment) -> dict | None:
    """Evidence-derived statistics using the shared scientific engine.

    Never fabricates values: everything is computed from the stored
    valid trials, theory provenance, simulation provenance and the
    committed prediction.
    """
    valid = [
        trial.calculated_period_s
        for trial in experiment.trials
        if trial.status.value == "valid"
        and trial.calculated_period_s is not None
    ]
    if not valid:
        return None

    average = mean(valid)
    theory = (
        experiment.theory.theoretical_period_s
        if experiment.theory is not None
        else None
    )
    simulation = (
        experiment.simulation.simulated_period_s
        if experiment.simulation is not None
        else None
    )

    comparison = None
    percentage_error = None
    prediction_percentage_error = None

    if theory is not None:
        comparison = compare_pendulum_periods(
            theoretical_period_s=theory,
            simulated_period_s=simulation,
            experimental_period_s=average,
        )
        percentage_error = (
            comparison["comparisons"]["experiment"]["percentage_error_percent"]
        )

    if (
        experiment.prediction is not None
        and experiment.prediction.predicted_period_s is not None
        and theory is not None
    ):
        prediction_percentage_error = (
            abs(experiment.prediction.predicted_period_s - theory) / theory
        ) * 100

    return {
        "number_of_trials": len(valid),
        "trial_periods_s": valid,
        "average_period_s": average,
        "standard_deviation_s": stdev(valid) if len(valid) > 1 else None,
        "comparison": comparison,
        "percentage_error_percent": percentage_error,
        "prediction_percentage_error_percent": prediction_percentage_error,
    }


def _average_period(experiment):
    if experiment is None:
        return None
    stats = _evidence_stats(experiment)
    return stats["average_period_s"] if stats else None


def _percentage_error(experiment):
    if experiment is None:
        return None
    stats = _evidence_stats(experiment)
    return stats["percentage_error_percent"] if stats else None


def _prediction_error(experiment):
    if experiment is None:
        return None
    stats = _evidence_stats(experiment)
    return stats["prediction_percentage_error_percent"] if stats else None
