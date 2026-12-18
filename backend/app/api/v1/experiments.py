"""Student Simple Pendulum experiment endpoints."""

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status

from app.api.dependencies import get_current_actor, get_unit_of_work
from app.core.domain_errors import (
    ConflictError,
    InvalidStateTransitionError,
    NotFoundError,
    PermissionDeniedError,
)
from app.core.unit_of_work import UnitOfWork
from app.models.experiment import Experiment
from app.models.identity import Actor
from app.schemas.pendulum_experiment import (
    ExplanationRequest,
    PendulumConfigurationView,
    PendulumCreateRequest,
    PendulumExperimentResponse,
    PendulumResults,
    PredictionRequest,
    PredictionView,
    SubmitRequest,
    TheoryView,
    TrialRequest,
    TrialView,
)
from app.services.pendulum_experiment import PendulumExperimentService

router = APIRouter(tags=["Pendulum Experiments"])


def _service(uow: UnitOfWork) -> PendulumExperimentService:
    return PendulumExperimentService(uow)


def _handle_error(exc: Exception) -> HTTPException:
    if isinstance(exc, NotFoundError):
        return HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        )

    if isinstance(exc, PermissionDeniedError):
        return HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=str(exc),
        )

    if isinstance(exc, (ConflictError, InvalidStateTransitionError)):
        return HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        )

    return HTTPException(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        detail="An unexpected error occurred.",
    )


def _to_trial_view(trial) -> TrialView:
    return TrialView(
        trial_number=trial.trial_number,
        entered_length=trial.entered_length,
        length_unit=trial.length_unit,
        entered_time=trial.entered_time,
        time_unit=trial.time_unit,
        oscillations_count=trial.oscillations_count,
        calculated_period_s=trial.calculated_period_s,
        status=trial.status.value,
        has_issue=trial.has_issue,
        issue_note=trial.issue_note,
        created_at=trial.created_at,
    )


def _to_response(experiment: Experiment) -> PendulumExperimentResponse:
    prediction = experiment.prediction
    theory = experiment.theory

    return PendulumExperimentResponse(
        id=experiment.experiment_id,
        group_id=experiment.group_id,
        title=experiment.title,
        status=experiment.status.value,
        revision_number=experiment.revision_number,
        configuration=PendulumConfigurationView(
            length_m=experiment.configuration.length_m,
            gravity_m_s2=experiment.configuration.gravity_m_s2,
            release_angle_deg=experiment.configuration.release_angle_deg,
        ),
        prediction=(
            PredictionView(
                submitted_at=prediction.submitted_at,
                predicted_period_s=prediction.predicted_period_s,
                explanation=prediction.explanation,
                confidence=prediction.confidence,
            )
            if prediction is not None
            else None
        ),
        theory=(
            TheoryView(
                theoretical_period_s=theory.theoretical_period_s,
                model_name=theory.model_name,
                model_version=theory.model_version,
                created_at=theory.created_at,
                assumptions=theory.assumptions,
            )
            if theory is not None
            else None
        ),
        trials=[
            _to_trial_view(trial)
            for trial in sorted(
                experiment.trials,
                key=lambda trial: trial.trial_number,
            )
        ],
        explanation=experiment.explanation,
        created_at=experiment.created_at,
        updated_at=experiment.updated_at,
    )


@router.post(
    "/groups/{group_id}/pendulum",
    status_code=status.HTTP_201_CREATED,
    response_model=PendulumExperimentResponse,
)
def create_pendulum_experiment(
    group_id: UUID,
    body: PendulumCreateRequest,
    actor: Actor = Depends(get_current_actor),
    unit_of_work: UnitOfWork = Depends(get_unit_of_work),
) -> PendulumExperimentResponse:
    """Create a new Simple Pendulum investigation for a group."""

    service = _service(unit_of_work)

    try:
        experiment = service.create_experiment(
            actor,
            group_id,
            title=body.title,
            length_m=body.length_m,
            gravity_m_s2=body.gravity_m_s2,
            release_angle_deg=body.release_angle_deg,
        )
    except Exception as exc:
        raise _handle_error(exc) from exc

    return _to_response(experiment)


@router.get(
    "/{experiment_id}",
    response_model=PendulumExperimentResponse,
)
def get_pendulum_experiment(
    experiment_id: UUID,
    actor: Actor = Depends(get_current_actor),
    unit_of_work: UnitOfWork = Depends(get_unit_of_work),
) -> PendulumExperimentResponse:
    """Load the current state of a pendulum investigation."""

    service = _service(unit_of_work)

    try:
        experiment = service.get_experiment(experiment_id, actor)
    except Exception as exc:
        raise _handle_error(exc) from exc

    return _to_response(experiment)


@router.put(
    "/{experiment_id}/prediction",
    response_model=PendulumExperimentResponse,
)
def save_prediction(
    experiment_id: UUID,
    body: PredictionRequest,
    actor: Actor = Depends(get_current_actor),
    unit_of_work: UnitOfWork = Depends(get_unit_of_work),
) -> PendulumExperimentResponse:
    """Save (or replace) the student's committed prediction."""

    service = _service(unit_of_work)

    try:
        experiment = service.save_prediction(
            experiment_id,
            actor,
            predicted_period_s=body.predicted_period_s,
            explanation=body.explanation,
            confidence=body.confidence,
        )
    except Exception as exc:
        raise _handle_error(exc) from exc

    return _to_response(experiment)


@router.post(
    "/{experiment_id}/trials",
    status_code=status.HTTP_201_CREATED,
    response_model=PendulumExperimentResponse,
)
def add_trial(
    experiment_id: UUID,
    body: TrialRequest,
    actor: Actor = Depends(get_current_actor),
    unit_of_work: UnitOfWork = Depends(get_unit_of_work),
) -> PendulumExperimentResponse:
    """Record one physical trial measured by the student.

    ``measured_time_s`` is the total time for ``oscillations_count``
    oscillations. The period is derived from these real measurements.
    """

    service = _service(unit_of_work)

    try:
        experiment = service.add_trial(
            experiment_id,
            actor,
            oscillations_count=body.oscillations_count,
            measured_time_s=body.measured_time_s,
            trial_number=body.trial_number,
            observation_note=body.observation_note,
        )
    except Exception as exc:
        raise _handle_error(exc) from exc

    return _to_response(experiment)


@router.get(
    "/{experiment_id}/results",
    response_model=PendulumResults,
)
def get_results(
    experiment_id: UUID,
    actor: Actor = Depends(get_current_actor),
    unit_of_work: UnitOfWork = Depends(get_unit_of_work),
) -> PendulumResults:
    """Compute results from the recorded valid trials."""

    service = _service(unit_of_work)

    try:
        results = service.compute_results(experiment_id, actor)
    except Exception as exc:
        raise _handle_error(exc) from exc

    return PendulumResults(**results)


@router.put(
    "/{experiment_id}/explanation",
    response_model=PendulumExperimentResponse,
)
def save_explanation(
    experiment_id: UUID,
    body: ExplanationRequest,
    actor: Actor = Depends(get_current_actor),
    unit_of_work: UnitOfWork = Depends(get_unit_of_work),
) -> PendulumExperimentResponse:
    """Save the student's analysis of the experiment."""

    service = _service(unit_of_work)

    try:
        experiment = service.save_explanation(
            experiment_id,
            actor,
            explanation=body.explanation,
        )
    except Exception as exc:
        raise _handle_error(exc) from exc

    return _to_response(experiment)


@router.post(
    "/{experiment_id}/submit",
    response_model=PendulumExperimentResponse,
)
def submit_experiment(
    experiment_id: UUID,
    body: SubmitRequest | None = None,
    actor: Actor = Depends(get_current_actor),
    unit_of_work: UnitOfWork = Depends(get_unit_of_work),
) -> PendulumExperimentResponse:
    """Submit the investigation for teacher review.

    Requires a committed prediction and at least one valid trial.
    Submission locks the evidence; it can no longer be changed.
    """

    service = _service(unit_of_work)
    reason = body.reason if body is not None else None

    try:
        experiment = service.submit_experiment(
            experiment_id,
            actor,
            reason=reason,
        )
    except Exception as exc:
        raise _handle_error(exc) from exc

    return _to_response(experiment)
