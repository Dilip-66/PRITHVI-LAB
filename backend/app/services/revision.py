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
