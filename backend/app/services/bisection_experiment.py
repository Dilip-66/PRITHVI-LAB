"""Application workflow for Bisection Method investigations.

Raw student inputs (expression, interval, tolerance) are preserved as the
configuration. The iteration table and root are derived by the scientific
engine and stored alongside them. Nothing is simulated or fabricated.
"""

from dataclasses import replace
from datetime import datetime
from uuid import UUID, uuid4

from app.core.domain_errors import (
    ConflictError,
    InvalidStateTransitionError,
)
from app.models.experiment import (
    BisectionConfiguration,
    BisectionIteration,
    BisectionPrediction,
    BisectionResult,
    Experiment,
    ExperimentStatus,
    ExperimentType,
)
from app.models.identity import Actor
from app.scientific_engine.bisection import (
    BisectionError,
    ExpressionError,
    MAX_ITERATIONS_LIMIT,
    solve_bisection,
)
from app.services.experiment_lifecycle import transition_experiment
from app.services.experiment_service_base import ExperimentServiceBase


class BisectionExperimentService(ExperimentServiceBase):
    """Manage student-owned bisection evidence."""

    EXPERIMENT_TYPES = (ExperimentType.BISECTION_METHOD,)

    @staticmethod
    def _require_configuration(experiment: Experiment) -> BisectionConfiguration:
        if experiment.bisection_configuration is None:
            raise ConflictError(
                "This investigation has no bisection configuration yet. "
                "Enter a function and interval before running the method."
            )
        return experiment.bisection_configuration

    @staticmethod
    def _to_decimal_number(value) -> float:
        # The engine returns Decimals; the aggregate stores finite floats.
        return float(value)

    @classmethod
    def _result_from_engine(cls, result: dict) -> BisectionResult:
        iterations = tuple(
            BisectionIteration(
                iteration=row["iteration"],
                left_endpoint=float(row["left_endpoint"]),
                right_endpoint=float(row["right_endpoint"]),
                midpoint=float(row["midpoint"]),
                f_left=float(row["f_left"]),
                f_right=float(row["f_right"]),
                f_mid=float(row["f_mid"]),
                interval_width=float(row["interval_width"]),
                error_estimate=float(row["error_estimate"]),
            )
            for row in result["iterations"]
        )
        return BisectionResult(
            root=float(result["root"]),
            residual=float(result["residual"]),
            absolute_residual=float(result["absolute_residual"]),
            converged=bool(result["converged"]),
            convergence_status=result["convergence_status"],
            termination_reason=result["termination_reason"],
            iterations=iterations,
            final_lower=float(result["final_left"]),
            final_upper=float(result["final_right"]),
            final_interval_width=float(result["final_interval_width"]),
            error_estimate=float(result["error_estimate"]),
        )

    def create_experiment(
        self,
        actor: Actor,
        group_id: UUID,
        *,
        title: str,
        expression: str | None = None,
        lower_bound: float | None = None,
        upper_bound: float | None = None,
        tolerance: float | None = None,
        max_iterations: int = 50,
        now: datetime | None = None,
    ) -> Experiment:
        created_at = now or self._now()

        group = self.uow.groups.get_by_id_for_update(group_id)
        self._require_active_member(actor, group)

        if not group.accepts_new_members():
            raise ConflictError(
                "This group is archived and no longer accepts experiments."
            )

        configuration = None
        if any(
            value is not None
            for value in (expression, lower_bound, upper_bound, tolerance)
        ):
            if any(
                value is None
                for value in (expression, lower_bound, upper_bound, tolerance)
            ):
                raise ValueError(
                    "Provide expression, lower_bound, upper_bound and tolerance together."
                )
            configuration = BisectionConfiguration(
                expression=expression,
                lower_bound=lower_bound,
                upper_bound=upper_bound,
                tolerance=tolerance,
                max_iterations=max_iterations,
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
            experiment_type=ExperimentType.BISECTION_METHOD,
            bisection_configuration=configuration,
        )

        self.uow.experiments.save(experiment)
        return experiment

    def update_configuration(
        self,
        experiment_id: UUID,
        actor: Actor,
        *,
        expression: str | None = None,
        lower_bound: float | None = None,
        upper_bound: float | None = None,
        tolerance: float | None = None,
        max_iterations: int | None = None,
        now: datetime | None = None,
    ) -> Experiment:
        """Set or refine the function/interval before running the method."""
        moment = now or self._now()
        experiment, _ = self._load_experiment_for_actor(
            experiment_id, actor, for_update=True
        )
        self._ensure_mutable(experiment)

        current = experiment.bisection_configuration
        configuration = BisectionConfiguration(
            expression=(
                expression
                if expression is not None
                else (current.expression if current else "")
            ),
            lower_bound=(
                lower_bound
                if lower_bound is not None
                else (current.lower_bound if current else 0.0)
            ),
            upper_bound=(
                upper_bound
                if upper_bound is not None
                else (current.upper_bound if current else 1.0)
            ),
            tolerance=(
                tolerance
                if tolerance is not None
                else (current.tolerance if current else 0.001)
            ),
            max_iterations=(
                max_iterations
                if max_iterations is not None
                else (current.max_iterations if current else 50)
            ),
        )

        experiment = replace(
            experiment,
            bisection_configuration=configuration,
            updated_at=moment,
        )
        return self._record_revision(
            experiment, actor, "bisection_configuration_updated", moment
        )

    def save_prediction(
        self,
        experiment_id: UUID,
        actor: Actor,
        *,
        predicted_root: float,
        explanation: str | None = None,
        confidence: float | None = None,
        now: datetime | None = None,
    ) -> Experiment:
        moment = now or self._now()
        experiment, _ = self._load_experiment_for_actor(
            experiment_id, actor, for_update=True
        )
        self._ensure_mutable(experiment)

        prediction = BisectionPrediction(
            submitted_at=moment,
            predicted_root=predicted_root,
            explanation=explanation,
            confidence=confidence,
        )

        experiment = replace(
            experiment,
            bisection_prediction=prediction,
            updated_at=moment,
        )
        return self._record_revision(
            experiment, actor, "prediction_saved", moment
        )

    def run_bisection(
        self,
        experiment_id: UUID,
        actor: Actor,
        *,
        expression: str | None = None,
        lower_bound: float | None = None,
        upper_bound: float | None = None,
        tolerance: float | None = None,
        max_iterations: int | None = None,
        now: datetime | None = None,
    ) -> Experiment:
        """Execute the Bisection Method and persist the derived evidence.

        The supplied values (if any) become the stored configuration; the
        engine output is stored as the result. No result is fabricated.
        """
        moment = now or self._now()
        experiment, _ = self._load_experiment_for_actor(
            experiment_id, actor, for_update=True
        )
        self._ensure_mutable(experiment)

        current = experiment.bisection_configuration
        expr = expression if expression is not None else (current.expression if current else None)
        a = lower_bound if lower_bound is not None else (current.lower_bound if current else None)
        b = upper_bound if upper_bound is not None else (current.upper_bound if current else None)
        tol = tolerance if tolerance is not None else (current.tolerance if current else None)
        max_iter = (
            max_iterations
            if max_iterations is not None
            else (current.max_iterations if current else 50)
        )

        if expr is None or a is None or b is None or tol is None:
            raise ValueError(
                "Provide a function, lower bound, upper bound and tolerance before running the method."
            )

        try:
            configuration = BisectionConfiguration(
                expression=expr,
                lower_bound=a,
                upper_bound=b,
                tolerance=tol,
                max_iterations=max_iter,
            )
        except ValueError as exc:
            raise ValueError(str(exc)) from exc

        try:
            engine_result = solve_bisection(
                configuration.expression,
                configuration.lower_bound,
                configuration.upper_bound,
                configuration.tolerance,
                configuration.max_iterations,
            )
        except (ExpressionError, BisectionError) as exc:
            # A domain/input error from the engine is surfaced as a
            # validation-style error (no result is fabricated).
            raise ValueError(str(exc)) from exc

        result = self._result_from_engine(engine_result)
        experiment = replace(
            experiment,
            bisection_configuration=configuration,
            bisection_result=result,
            updated_at=moment,
        )
        return self._record_revision(
            experiment, actor, "bisection_result_computed", moment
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

        normalized = explanation.strip()
        if not normalized:
            raise ValueError("Explanation cannot be empty.")

        experiment = replace(
            experiment,
            explanation=normalized,
            updated_at=moment,
        )
        return self._record_revision(
            experiment, actor, "explanation_saved", moment
        )

    def get_experiment(
        self,
        experiment_id: UUID,
        actor: Actor,
    ) -> Experiment:
        experiment, _ = self._load_experiment_for_actor(experiment_id, actor)
        return experiment

    def submit_experiment(
        self,
        experiment_id: UUID,
        actor: Actor,
        *,
        reason: str | None = None,
        now: datetime | None = None,
    ) -> Experiment:
        moment = now or self._now()
        experiment, _ = self._load_experiment_for_actor(
            experiment_id, actor, for_update=True
        )
        self._ensure_mutable(experiment)

        missing: list[str] = []
        if experiment.bisection_prediction is None:
            missing.append("a prediction")
        if experiment.bisection_configuration is None:
            missing.append("a configuration")
        if experiment.bisection_result is None:
            missing.append("a bisection run result")
        if experiment.explanation is None or not experiment.explanation.strip():
            missing.append("an explanation")
        if missing:
            raise ConflictError(
                "Submission requires "
                + ", ".join(missing)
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
