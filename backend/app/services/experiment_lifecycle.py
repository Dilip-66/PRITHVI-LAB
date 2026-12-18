"""Experiment lifecycle transitions for PRITHVI LAB.

The lifecycle is deliberately linear and one-way. Every transition returns
a new immutable ``Experiment`` and preserves all existing evidence.
"""

from dataclasses import replace
from datetime import datetime

from app.core.domain_errors import InvalidStateTransitionError
from app.models.experiment import Experiment, ExperimentStatus


_ALLOWED_TRANSITIONS: dict[ExperimentStatus, frozenset[ExperimentStatus]] = {
    ExperimentStatus.DRAFT: frozenset({ExperimentStatus.IN_PROGRESS}),
    ExperimentStatus.IN_PROGRESS: frozenset({ExperimentStatus.SUBMITTED}),
    # SUBMITTED may advance to REVIEWED (teacher decision) or back to
    # IN_PROGRESS through the explicit returned-for-correction path.
    ExperimentStatus.SUBMITTED: frozenset(
        {ExperimentStatus.REVIEWED, ExperimentStatus.IN_PROGRESS}
    ),
    ExperimentStatus.REVIEWED: frozenset(),
}


def _require_aware(value: object, field_name: str) -> datetime:
    if not isinstance(value, datetime):
        raise ValueError(
            f"{field_name} must be a timezone-aware datetime, "
            f"got {type(value).__name__}."
        )

    if value.tzinfo is None or value.utcoffset() is None:
        raise ValueError(f"{field_name} must be timezone-aware.")

    return value


def transition_experiment(
    experiment: Experiment,
    new_status: ExperimentStatus | str,
    now: datetime,
) -> Experiment:
    """Return a new experiment in the requested permitted status.

    DRAFT -> IN_PROGRESS -> SUBMITTED -> REVIEWED is the normal path.
    A submitted experiment may additionally return to IN_PROGRESS through
    the explicit returned-for-correction flow; that never rewrites prior
    revisions. REVIEWED is terminal. The original experiment is never
    mutated.
    """
    if not isinstance(experiment, Experiment):
        raise ValueError("experiment must be an Experiment instance.")

    current_time = _require_aware(now, "now")

    try:
        target_status = (
            new_status
            if isinstance(new_status, ExperimentStatus)
            else ExperimentStatus(new_status)
        )
    except (TypeError, ValueError):
        raise InvalidStateTransitionError(
            "new_status must be a valid ExperimentStatus."
        ) from None

    allowed_targets = _ALLOWED_TRANSITIONS.get(
        experiment.status, frozenset()
    )

    if target_status not in allowed_targets:
        raise InvalidStateTransitionError(
            f"Cannot transition experiment from "
            f"{experiment.status.value} to {target_status.value}."
        )

    if current_time < experiment.updated_at:
        raise InvalidStateTransitionError(
            "updated_at cannot move backwards."
        )

    return replace(
        experiment,
        status=target_status,
        updated_at=current_time,
    )
