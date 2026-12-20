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
from app.models.experiment import Experiment, ExperimentType
from app.models.identity import Actor
from app.schemas.measurement_experiment import (
    MeasurementConfigurationPayload,
    MeasurementConfigurationView,
    MeasurementCreateRequest,
    MeasurementExperimentResponse,
    MeasurementPredictionRequest,
    MeasurementPredictionView,
    MeasurementReadingRequest,
    MeasurementReadingView,
)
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
from app.services.measurement_experiment import MeasurementExperimentService
from app.services.pendulum_experiment import PendulumExperimentService

router = APIRouter(tags=["Pendulum Experiments"])


def _service(uow: UnitOfWork) -> PendulumExperimentService:
    return PendulumExperimentService(uow)


def _measurement_service(uow: UnitOfWork) -> MeasurementExperimentService:
    return MeasurementExperimentService(uow)


def _is_measurement(uow: UnitOfWork, experiment_id: UUID) -> bool:
    experiment = uow.experiments.get_by_id(experiment_id)
    return (
        experiment is not None
        and experiment.experiment_type.is_measurement
    )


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

    if isinstance(exc, ValueError):
        return HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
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
    configuration = experiment.configuration
    if configuration is None:
        raise ValueError(
            "This experiment has no pendulum configuration."
        )

    return PendulumExperimentResponse(
        id=experiment.experiment_id,
        group_id=experiment.group_id,
        title=experiment.title,
        status=experiment.status.value,
        revision_number=experiment.revision_number,
        configuration=PendulumConfigurationView(
            length_m=configuration.length_m,
            gravity_m_s2=configuration.gravity_m_s2,
            release_angle_deg=configuration.release_angle_deg,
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


def _to_measurement_response(
    experiment: Experiment,
) -> MeasurementExperimentResponse:
    configuration = experiment.measurement_configuration
    if configuration is None:
        raise ValueError(
            "This experiment has no measurement configuration."
        )
    prediction = experiment.measurement_prediction

    return MeasurementExperimentResponse(
        id=experiment.experiment_id,
        group_id=experiment.group_id,
        title=experiment.title,
        experiment_type=experiment.experiment_type.value,
        status=experiment.status.value,
        revision_number=experiment.revision_number,
        configuration=MeasurementConfigurationView(
            instrument=configuration.instrument.value,
            unit=configuration.unit,
            zero_error_mm=configuration.zero_error_mm,
            zero_correction_mm=configuration.zero_correction_mm,
            least_count_mm=configuration.least_count_mm,
            main_scale_division_mm=configuration.main_scale_division_mm,
            vernier_divisions=configuration.vernier_divisions,
            pitch_mm=configuration.pitch_mm,
            thimble_divisions=configuration.thimble_divisions,
            max_range_mm=configuration.max_range_mm,
        ),
        prediction=(
            MeasurementPredictionView(
                submitted_at=prediction.submitted_at,
                predicted_value_mm=prediction.predicted_value_mm,
                explanation=prediction.explanation,
                confidence=prediction.confidence,
            )
            if prediction is not None
            else None
        ),
        trials=[
            MeasurementReadingView(
                trial_number=reading.trial_number,
                main_scale_reading_mm=reading.main_scale_reading_mm,
                scale_division=reading.scale_division,
                observed_mm=reading.observed_mm,
                zero_error_mm=reading.zero_error_mm,
                corrected_mm=reading.corrected_mm,
                status=reading.status.value,
                note=reading.note,
                created_at=reading.created_at,
            )
            for reading in sorted(
                experiment.measurement_readings,
                key=lambda reading: reading.trial_number,
            )
        ],
        explanation=experiment.explanation,
        created_at=experiment.created_at,
        updated_at=experiment.updated_at,
    )


@router.post(
    "/groups/{group_id}/measurement",
    status_code=status.HTTP_201_CREATED,
    response_model=MeasurementExperimentResponse,
)
def create_measurement_experiment(
    group_id: UUID,
    body: MeasurementCreateRequest,
    actor: Actor = Depends(get_current_actor),
    unit_of_work: UnitOfWork = Depends(get_unit_of_work),
) -> MeasurementExperimentResponse:
    """Create a Vernier caliper or micrometer investigation for a group."""

    service = _measurement_service(unit_of_work)
    configuration = body.configuration

    try:
        experiment = service.create_experiment(
            actor,
            group_id,
            title=body.title,
            instrument=configuration.instrument,
            unit=configuration.unit,
            zero_error_mm=configuration.zero_error_mm,
            main_scale_division_mm=configuration.main_scale_division_mm,
            vernier_divisions=configuration.vernier_divisions,
            pitch_mm=configuration.pitch_mm,
            thimble_divisions=configuration.thimble_divisions,
            max_range_mm=configuration.max_range_mm,
        )
    except Exception as exc:
        raise _handle_error(exc) from exc

    return _to_measurement_response(experiment)


@router.post(
    "/{experiment_id}/readings",
    status_code=status.HTTP_201_CREATED,
    response_model=MeasurementExperimentResponse,
)
def add_measurement_reading(
    experiment_id: UUID,
    body: MeasurementReadingRequest,
    actor: Actor = Depends(get_current_actor),
    unit_of_work: UnitOfWork = Depends(get_unit_of_work),
) -> MeasurementExperimentResponse:
    """Record one preserved precision reading (raw + corrected)."""

    service = _measurement_service(unit_of_work)

    try:
        experiment = service.add_reading(
            experiment_id,
            actor,
            main_scale_reading_mm=body.main_scale_reading_mm,
            scale_division=body.scale_division,
            trial_number=body.trial_number,
            note=body.note,
        )
    except Exception as exc:
        raise _handle_error(exc) from exc

    return _to_measurement_response(experiment)


@router.put(
    "/{experiment_id}/measurement-prediction",
    response_model=MeasurementExperimentResponse,
)
def save_measurement_prediction(
    experiment_id: UUID,
    body: MeasurementPredictionRequest,
    actor: Actor = Depends(get_current_actor),
    unit_of_work: UnitOfWork = Depends(get_unit_of_work),
) -> MeasurementExperimentResponse:
    """Save the expected measurement committed before readings."""

    service = _measurement_service(unit_of_work)

    try:
        experiment = service.save_prediction(
            experiment_id,
            actor,
            predicted_value_mm=body.predicted_value_mm,
            explanation=body.explanation,
            confidence=body.confidence,
        )
    except Exception as exc:
        raise _handle_error(exc) from exc

    return _to_measurement_response(experiment)


@router.put(
    "/{experiment_id}/measurement-configuration",
    response_model=MeasurementExperimentResponse,
)
def update_measurement_configuration(
    experiment_id: UUID,
    body: MeasurementConfigurationPayload,
    actor: Actor = Depends(get_current_actor),
    unit_of_work: UnitOfWork = Depends(get_unit_of_work),
) -> MeasurementExperimentResponse:
    """Refine the instrument specification before readings are recorded."""

    service = _measurement_service(unit_of_work)

    try:
        experiment = service.update_configuration(
            experiment_id,
            actor,
            unit=body.unit,
            zero_error_mm=body.zero_error_mm,
            main_scale_division_mm=body.main_scale_division_mm,
            vernier_divisions=body.vernier_divisions,
            pitch_mm=body.pitch_mm,
            thimble_divisions=body.thimble_divisions,
            max_range_mm=body.max_range_mm,
        )
    except Exception as exc:
        raise _handle_error(exc) from exc

    return _to_measurement_response(experiment)


@router.get("/{experiment_id}/measurement-results")
def get_measurement_results(
    experiment_id: UUID,
    actor: Actor = Depends(get_current_actor),
    unit_of_work: UnitOfWork = Depends(get_unit_of_work),
) -> dict:
    """Compute mean, spread and uncertainty from the preserved readings."""

    service = _measurement_service(unit_of_work)

    try:
        return service.compute_results(experiment_id, actor)
    except Exception as exc:
        raise _handle_error(exc) from exc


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
    response_model=None,
)
def save_explanation(
    experiment_id: UUID,
    body: ExplanationRequest,
    actor: Actor = Depends(get_current_actor),
    unit_of_work: UnitOfWork = Depends(get_unit_of_work),
) -> dict | PendulumExperimentResponse:
    """Save the student's analysis of the experiment."""

    try:
        if _is_measurement(unit_of_work, experiment_id):
            experiment = _measurement_service(unit_of_work).save_explanation(
                experiment_id,
                actor,
                explanation=body.explanation,
            )
            return _to_measurement_response(experiment)

        experiment = _service(unit_of_work).save_explanation(
            experiment_id,
            actor,
            explanation=body.explanation,
        )
    except Exception as exc:
        raise _handle_error(exc) from exc

    return _to_response(experiment)


@router.post(
    "/{experiment_id}/submit",
    response_model=None,
)
def submit_experiment(
    experiment_id: UUID,
    body: SubmitRequest | None = None,
    actor: Actor = Depends(get_current_actor),
    unit_of_work: UnitOfWork = Depends(get_unit_of_work),
) -> dict | PendulumExperimentResponse:
    """Submit the investigation for teacher review.

    Requires a committed prediction and at least one valid trial.
    Submission locks the evidence; it can no longer be changed.
    """

    reason = body.reason if body is not None else None

    try:
        if _is_measurement(unit_of_work, experiment_id):
            experiment = _measurement_service(unit_of_work).submit_experiment(
                experiment_id,
                actor,
                reason=reason,
            )
            return _to_measurement_response(experiment)

        experiment = _service(unit_of_work).submit_experiment(
            experiment_id,
            actor,
            reason=reason,
        )
    except Exception as exc:
        raise _handle_error(exc) from exc

    return _to_response(experiment)
