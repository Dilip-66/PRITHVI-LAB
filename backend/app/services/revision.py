"""Immutable experiment revision creation for PRITHVI LAB."""

from datetime import datetime
from uuid import UUID, uuid4

from app.models.experiment import (
    Experiment,
    ExperimentEvidenceSnapshot,
    ExperimentRevision,
)


def create_experiment_revision(
    experiment: Experiment,
    created_by_actor_id: UUID,
    reason: str,
    created_at: datetime,
) -> ExperimentRevision:
    """Capture an immutable revision without mutating the experiment.

    The returned revision references the original experiment, preserves all
    current evidence, and carries the next revision number. Persisting the
    aggregated revision number is a repository responsibility.
    """
    if not isinstance(experiment, Experiment):
        raise ValueError("experiment must be an Experiment instance.")

    snapshot = ExperimentEvidenceSnapshot(
        title=experiment.title,
        configuration=experiment.configuration,
        prediction=experiment.prediction,
        simulation=experiment.simulation,
        theory=experiment.theory,
        trials=experiment.trials,
        explanation=experiment.explanation,
        experiment_type=experiment.experiment_type,
        measurement_configuration=experiment.measurement_configuration,
        measurement_prediction=experiment.measurement_prediction,
        measurement_readings=experiment.measurement_readings,
        calorimetry_configuration=experiment.calorimetry_configuration,
        calorimetry_prediction=experiment.calorimetry_prediction,
        calorimetry_observations=experiment.calorimetry_observations,
        bisection_configuration=experiment.bisection_configuration,
        bisection_prediction=experiment.bisection_prediction,
        bisection_result=experiment.bisection_result,
    )

    return ExperimentRevision(
        revision_id=uuid4(),
        experiment_id=experiment.experiment_id,
        revision_number=experiment.revision_number + 1,
        snapshot=snapshot,
        created_by_actor_id=created_by_actor_id,
        reason=reason,
        created_at=created_at,
    )
