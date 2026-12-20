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
from app.schemas.calorimetry_experiment import (
    CalorimetryConfigurationPayload,
    CalorimetryConfigurationView,
    CalorimetryCreateRequest,
    CalorimetryExperimentResponse,
    CalorimetryObservationRequest,
    CalorimetryObservationView,
    CalorimetryPredictionRequest,
    CalorimetryPredictionView,
)
from app.schemas.bisection_experiment import (
    BisectionConfigurationRequest,
    BisectionConfigurationView,
    BisectionCreateRequest,
    BisectionExperimentResponse,
    BisectionIterationView,
    BisectionPredictionRequest,
    BisectionPredictionView,
    BisectionResultView,
    BisectionRunRequest,
)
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
from app.schemas.pendulum_experiment import (    ExplanationRequest,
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
from app.services.calorimetry_experiment import CalorimetryExperimentService
from app.services.bisection_experiment import BisectionExperimentService
from app.services.pendulum_experiment import PendulumExperimentService
from app.scientific_engine.calorimetry import (
    limiting_reagent,
    moles_from_concentration,
)

router = APIRouter(tags=["Pendulum Experiments"])


def _service(uow: UnitOfWork) -> PendulumExperimentService:
    return PendulumExperimentService(uow)


def _measurement_service(uow: UnitOfWork) -> MeasurementExperimentService:
    return MeasurementExperimentService(uow)


def _calorimetry_service(uow: UnitOfWork) -> CalorimetryExperimentService:
    return CalorimetryExperimentService(uow)


def _bisection_service(uow: UnitOfWork) -> BisectionExperimentService:
    return BisectionExperimentService(uow)


def _experiment_type(
    uow: UnitOfWork, experiment_id: UUID
) -> ExperimentType | None:
    experiment = uow.experiments.get_by_id(experiment_id)
    return experiment.experiment_type if experiment is not None else None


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


def _to_pendulum_response(
    experiment: Experiment,
) -> PendulumExperimentResponse:
    configuration = experiment.configuration  # type: ignore[attr-dict]
    if configuration is None:
        raise ValueError(
            "This experiment has no pendulum configuration."
        )
    prediction = experiment.prediction
    theory = experiment.theory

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
                assumptions=theory.assumptions,
                created_at=theory.created_at,
            )
            if theory is not None
            else None
        ),
        trials=[
            TrialView(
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
            for trial in experiment.trials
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
    "/{experiment_id}/trials",
    status_code=status.HTTP_201_CREATED,
    response_model=PendulumExperimentResponse,
)
def add_pendulum_trial(
    experiment_id: UUID,
    body: TrialRequest,
    actor: Actor = Depends(get_current_actor),
    unit_of_work: UnitOfWork = Depends(get_unit_of_work),
) -> PendulumExperimentResponse:
    """Record a pendulum trial (oscillations + measured time)."""

    service = PendulumExperimentService(unit_of_work)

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

    return _to_pendulum_response(experiment)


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
    "/{experiment_id}/prediction",
    response_model=PendulumExperimentResponse,
)
def save_pendulum_prediction(
    experiment_id: UUID,
    body: PredictionRequest,
    actor: Actor = Depends(get_current_actor),
    unit_of_work: UnitOfWork = Depends(get_unit_of_work),
) -> PendulumExperimentResponse:
    """Save a pendulum prediction (period in seconds)."""

    service = PendulumExperimentService(unit_of_work)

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

    return _to_pendulum_response(experiment)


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
    """Save a measurement prediction (value in mm)."""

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


def _to_calorimetry_response(
    experiment: Experiment,
) -> CalorimetryExperimentResponse:
    configuration = experiment.calorimetry_configuration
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
        configuration_view = CalorimetryConfigurationView(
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
            acid_mol=float(reagent["acid_mol"]),
            base_mol=float(reagent["base_mol"]),
            limiting_reagent=reagent["limiting_reagent"],
            moles_neutralized_mol=float(
                reagent["moles_neutralized_mol"]
            ),
        )

    prediction = experiment.calorimetry_prediction
    prediction_view = (
        CalorimetryPredictionView(
            submitted_at=prediction.submitted_at,
            predicted_molar_enthalpy_kj_mol=(
                prediction.predicted_molar_enthalpy_kj_mol
            ),
            explanation=prediction.explanation,
            confidence=prediction.confidence,
        )
        if prediction is not None
        else None
    )

    return CalorimetryExperimentResponse(
        id=experiment.experiment_id,
        group_id=experiment.group_id,
        title=experiment.title,
        experiment_type=experiment.experiment_type.value,
        status=experiment.status.value,
        revision_number=experiment.revision_number,
        configuration=configuration_view,
        prediction=prediction_view,
        observations=[
            CalorimetryObservationView(
                trial_number=observation.trial_number,
                initial_temperature_c=observation.initial_temperature_c,
                final_temperature_c=observation.final_temperature_c,
                delta_t_c=(
                    observation.final_temperature_c
                    - observation.initial_temperature_c
                ),
                status=observation.status.value,
                note=observation.note,
                created_at=observation.created_at,
            )
            for observation in sorted(
                experiment.calorimetry_observations,
                key=lambda observation: observation.trial_number,
            )
        ],
        explanation=experiment.explanation,
        created_at=experiment.created_at,
        updated_at=experiment.updated_at,
    )


def _to_bisection_response(experiment: Experiment) -> BisectionExperimentResponse:
    configuration = experiment.bisection_configuration
    prediction = experiment.bisection_prediction
    result = experiment.bisection_result
    return BisectionExperimentResponse(
        id=experiment.experiment_id,
        group_id=experiment.group_id,
        title=experiment.title,
        experiment_type=experiment.experiment_type.value,
        status=experiment.status.value,
        revision_number=experiment.revision_number,
        configuration=(
            BisectionConfigurationView(
                expression=configuration.expression,
                lower_bound=configuration.lower_bound,
                upper_bound=configuration.upper_bound,
                tolerance=configuration.tolerance,
                max_iterations=configuration.max_iterations,
            )
            if configuration is not None
            else None
        ),
        prediction=(
            BisectionPredictionView(
                submitted_at=prediction.submitted_at,
                predicted_root=prediction.predicted_root,
                explanation=prediction.explanation,
                confidence=prediction.confidence,
            )
            if prediction is not None
            else None
        ),
        result=(
            BisectionResultView(
                root=result.root,
                residual=result.residual,
                absolute_residual=result.absolute_residual,
                converged=result.converged,
                convergence_status=result.convergence_status,
                termination_reason=result.termination_reason,
                iterations=[
                    BisectionIterationView(
                        iteration=item.iteration,
                        left_endpoint=item.left_endpoint,
                        right_endpoint=item.right_endpoint,
                        midpoint=item.midpoint,
                        f_left=item.f_left,
                        f_right=item.f_right,
                        f_mid=item.f_mid,
                        interval_width=item.interval_width,
                        error_estimate=item.error_estimate,
                    )
                    for item in result.iterations
                ],
                final_lower=result.final_lower,
                final_upper=result.final_upper,
                final_interval_width=result.final_interval_width,
                error_estimate=result.error_estimate,
            )
            if result is not None
            else None
        ),
        explanation=experiment.explanation,
        created_at=experiment.created_at,
        updated_at=experiment.updated_at,
    )

@router.post(
    "/groups/{group_id}/calorimetry",
    status_code=status.HTTP_201_CREATED,
    response_model=CalorimetryExperimentResponse,
)
def create_calorimetry_experiment(
    group_id: UUID,
    body: CalorimetryCreateRequest,
    actor: Actor = Depends(get_current_actor),
    unit_of_work: UnitOfWork = Depends(get_unit_of_work),
) -> CalorimetryExperimentResponse:
    """Create a solution calorimetry investigation for a group."""

    service = _calorimetry_service(unit_of_work)
    configuration = body.configuration

    try:
        experiment = service.create_experiment(
            actor,
            group_id,
            title=body.title,
            solution_mass_g=(
                configuration.solution_mass_g if configuration else None
            ),
            specific_heat_capacity_j_g_k=(
                configuration.specific_heat_capacity_j_g_k
                if configuration
                else None
            ),
            calorimeter_heat_capacity_j_k=(
                configuration.calorimeter_heat_capacity_j_k
                if configuration
                else 0.0
            ),
            acid_concentration_mol_l=(
                configuration.acid_concentration_mol_l
                if configuration
                else None
            ),
            acid_volume_ml=(
                configuration.acid_volume_ml if configuration else None
            ),
            base_concentration_mol_l=(
                configuration.base_concentration_mol_l
                if configuration
                else None
            ),
            base_volume_ml=(
                configuration.base_volume_ml if configuration else None
            ),
        )
    except Exception as exc:
        raise _handle_error(exc) from exc

    return _to_calorimetry_response(experiment)


@router.put(
    "/{experiment_id}/calorimetry-configuration",
    response_model=CalorimetryExperimentResponse,
)
def update_calorimetry_configuration(
    experiment_id: UUID,
    body: CalorimetryConfigurationPayload,
    actor: Actor = Depends(get_current_actor),
    unit_of_work: UnitOfWork = Depends(get_unit_of_work),
) -> CalorimetryExperimentResponse:
    """Set or refine the solution/calorimeter specification."""

    service = _calorimetry_service(unit_of_work)

    try:
        experiment = service.update_configuration(
            experiment_id,
            actor,
            solution_mass_g=body.solution_mass_g,
            specific_heat_capacity_j_g_k=(
                body.specific_heat_capacity_j_g_k
            ),
            calorimeter_heat_capacity_j_k=(
                body.calorimeter_heat_capacity_j_k
            ),
            acid_concentration_mol_l=body.acid_concentration_mol_l,
            acid_volume_ml=body.acid_volume_ml,
            base_concentration_mol_l=body.base_concentration_mol_l,
            base_volume_ml=body.base_volume_ml,
        )
    except Exception as exc:
        raise _handle_error(exc) from exc

    return _to_calorimetry_response(experiment)


@router.put(
    "/{experiment_id}/calorimetry-prediction",
    response_model=CalorimetryExperimentResponse,
)
def save_calorimetry_prediction(
    experiment_id: UUID,
    body: CalorimetryPredictionRequest,
    actor: Actor = Depends(get_current_actor),
    unit_of_work: UnitOfWork = Depends(get_unit_of_work),
) -> CalorimetryExperimentResponse:
    """Save the expected molar enthalpy committed before mixing."""

    service = _calorimetry_service(unit_of_work)

    try:
        experiment = service.save_prediction(
            experiment_id,
            actor,
            predicted_molar_enthalpy_kj_mol=(
                body.predicted_molar_enthalpy_kj_mol
            ),
            explanation=body.explanation,
            confidence=body.confidence,
        )
    except Exception as exc:
        raise _handle_error(exc) from exc

    return _to_calorimetry_response(experiment)


@router.post(
    "/{experiment_id}/calorimetry-observations",
    status_code=status.HTTP_201_CREATED,
    response_model=CalorimetryExperimentResponse,
)
def add_calorimetry_observation(
    experiment_id: UUID,
    body: CalorimetryObservationRequest,
    actor: Actor = Depends(get_current_actor),
    unit_of_work: UnitOfWork = Depends(get_unit_of_work),
) -> CalorimetryExperimentResponse:
    """Record one preserved temperature observation (raw evidence)."""

    service = _calorimetry_service(unit_of_work)

    try:
        experiment = service.add_observation(
            experiment_id,
            actor,
            initial_temperature_c=body.initial_temperature_c,
            final_temperature_c=body.final_temperature_c,
            trial_number=body.trial_number,
            note=body.note,
        )
    except Exception as exc:
        raise _handle_error(exc) from exc

    return _to_calorimetry_response(experiment)


@router.get("/{experiment_id}/calorimetry-results")
def get_calorimetry_results(
    experiment_id: UUID,
    unit_of_work: UnitOfWork = Depends(get_unit_of_work),
    actor: Actor = Depends(get_current_actor),
):
    """Derived heats and molar enthalpy from the preserved temperatures."""
    service = _calorimetry_service(unit_of_work)

    try:
        results = service.compute_results(experiment_id, actor)

    except Exception as exc:
        raise _handle_error(exc)

    return results


# ------------------------------------------------------------------ #
# Bisection Method
# ------------------------------------------------------------------ #


@router.post(
    "/groups/{group_id}/bisection",
    response_model=BisectionExperimentResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_bisection_experiment(
    group_id: UUID,
    request: BisectionCreateRequest,
    unit_of_work: UnitOfWork = Depends(get_unit_of_work),
    actor: Actor = Depends(get_current_actor),
) -> BisectionExperimentResponse:
    """Create a Bisection Method investigation for a group."""
    service = _bisection_service(unit_of_work)

    try:
        config = request.configuration
        experiment = service.create_experiment(
            actor,
            group_id,
            title=request.title,
            expression=config.expression if config else None,
            lower_bound=config.lower_bound if config else None,
            upper_bound=config.upper_bound if config else None,
            tolerance=config.tolerance if config else None,
            max_iterations=config.max_iterations if config else 50,
        )

    except Exception as exc:
        raise _handle_error(exc)

    return _to_bisection_response(experiment)


@router.put(
    "/{experiment_id}/bisection-configuration",
    response_model=BisectionExperimentResponse,
)
def update_bisection_configuration(
    experiment_id: UUID,
    request: BisectionConfigurationRequest,
    unit_of_work: UnitOfWork = Depends(get_unit_of_work),
    actor: Actor = Depends(get_current_actor),
) -> BisectionExperimentResponse:
    service = _bisection_service(unit_of_work)

    try:
        experiment = service.update_configuration(
            experiment_id,
            actor,
            expression=request.expression,
            lower_bound=request.lower_bound,
            upper_bound=request.upper_bound,
            tolerance=request.tolerance,
            max_iterations=request.max_iterations,
        )

    except Exception as exc:
        raise _handle_error(exc)

    return _to_bisection_response(experiment)


@router.put(
    "/{experiment_id}/bisection-prediction",
    response_model=BisectionExperimentResponse,
)
def save_bisection_prediction(
    experiment_id: UUID,
    request: BisectionPredictionRequest,
    unit_of_work: UnitOfWork = Depends(get_unit_of_work),
    actor: Actor = Depends(get_current_actor),
) -> BisectionExperimentResponse:
    service = _bisection_service(unit_of_work)

    try:
        experiment = service.save_prediction(
            experiment_id,
            actor,
            predicted_root=request.predicted_root,
            explanation=request.explanation,
            confidence=request.confidence,
        )

    except Exception as exc:
        raise _handle_error(exc)

    return _to_bisection_response(experiment)


@router.post(
    "/{experiment_id}/bisection-run",
    response_model=BisectionExperimentResponse,
)
def run_bisection_method(
    experiment_id: UUID,
    request: BisectionRunRequest,
    unit_of_work: UnitOfWork = Depends(get_unit_of_work),
    actor: Actor = Depends(get_current_actor),
) -> BisectionExperimentResponse:
    """Run the Bisection Method and persist the iteration evidence."""
    service = _bisection_service(unit_of_work)

    try:
        experiment = service.run_bisection(
            experiment_id,
            actor,
            expression=request.expression,
            lower_bound=request.lower_bound,
            upper_bound=request.upper_bound,
            tolerance=request.tolerance,
            max_iterations=request.max_iterations,
        )

    except Exception as exc:
        raise _handle_error(exc)

    return _to_bisection_response(experiment)


@router.get(
    "/{experiment_id}/bisection-results",
    response_model=BisectionExperimentResponse,
)
def get_bisection_results(
    experiment_id: UUID,
    unit_of_work: UnitOfWork = Depends(get_unit_of_work),
    actor: Actor = Depends(get_current_actor),
) -> BisectionExperimentResponse:
    service = _bisection_service(unit_of_work)

    try:
        experiment = service.get_experiment(experiment_id, actor)

    except Exception as exc:
        raise _handle_error(exc)

    return _to_bisection_response(experiment)


@router.put(
    "/{experiment_id}/explanation",
    response_model=None,
)
def save_explanation(
    experiment_id: UUID,
    body: ExplanationRequest,
    actor: Actor = Depends(get_current_actor),
    unit_of_work: UnitOfWork = Depends(get_unit_of_work),
):
    """Save the student's explanation for an investigation."""
    try:
        experiment_type = _experiment_type(unit_of_work, experiment_id)
        if experiment_type is not None and experiment_type.is_calorimetry:
            experiment = _calorimetry_service(unit_of_work).save_explanation(
                experiment_id, actor, explanation=body.explanation
            )
            return _to_calorimetry_response(experiment)
        if experiment_type is not None and experiment_type.is_precision_measurement:
            experiment = _measurement_service(unit_of_work).save_explanation(
                experiment_id, actor, explanation=body.explanation
            )
            return _to_measurement_response(experiment)
        if experiment_type is not None and experiment_type.is_bisection:
            experiment = _bisection_service(unit_of_work).save_explanation(
                experiment_id, actor, explanation=body.explanation
            )
            return _to_bisection_response(experiment)
        experiment = _service(unit_of_work).save_explanation(
            experiment_id, actor, explanation=body.explanation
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
        experiment_type = _experiment_type(unit_of_work, experiment_id)
        if experiment_type is not None and experiment_type.is_calorimetry:
            experiment = _calorimetry_service(
                unit_of_work
            ).submit_experiment(
                experiment_id,
                actor,
                reason=reason,
            )
            return _to_calorimetry_response(experiment)
        if (
            experiment_type is not None
            and experiment_type.is_precision_measurement
        ):
            experiment = _measurement_service(unit_of_work).submit_experiment(
                experiment_id,
                actor,
                reason=reason,
            )
            return _to_measurement_response(experiment)
        if experiment_type is not None and experiment_type.is_bisection:
            experiment = _bisection_service(unit_of_work).submit_experiment(
                experiment_id,
                actor,
                reason=reason,
            )
            return _to_bisection_response(experiment)

        experiment = _service(unit_of_work).submit_experiment(
            experiment_id,
            actor,
            reason=reason,
        )
    except Exception as exc:
        raise _handle_error(exc) from exc

    return _to_response(experiment)
