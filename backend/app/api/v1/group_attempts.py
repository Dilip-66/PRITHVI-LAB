"""Group attempt routes: create-or-get, read, submit, simulation provenance.

The scientific evidence endpoints (prediction, trials, results,
explanation) are the existing experiment routes under /experiments; they
accept the scoped group pass because it resolves to the group runner
actor, an active member of the group.
"""

from uuid import UUID

from fastapi import APIRouter, Body, Depends, HTTPException, status
from pydantic import BaseModel, Field

from app.api.dependencies import get_current_actor, get_unit_of_work
from app.core.domain_errors import (
    ConflictError,
    InvalidStateTransitionError,
    NotFoundError,
    PermissionDeniedError,
)
from app.core.unit_of_work import UnitOfWork
from app.models.identity import Actor
from app.services.group_attempt_application import (
    GroupAttemptApplicationService,
)
from app.services.pendulum_experiment import PendulumExperimentService

router = APIRouter(tags=["Group Attempts"])


class GroupAttemptCreateRequest(BaseModel):
    group_id: UUID | None = None
    title: str = Field(default="Simple Pendulum Investigation", min_length=1, max_length=160)
    length_m: float = Field(default=1.0, gt=0, le=10)
    gravity_m_s2: float = Field(default=9.81, gt=0, le=30)
    release_angle_deg: float = Field(default=10.0, gt=0, le=90)
    # Optional precision-measurement configuration (ignored by pendulum
    # investigations). The instrument specification always comes from the
    # client-entered configuration, never from an assumed default.
    instrument: str | None = None
    unit: str = Field(default="mm", pattern="^(mm|cm)$")
    zero_error_mm: float = Field(default=0.0, ge=-1, le=1)
    main_scale_division_mm: float = Field(default=1.0, gt=0, le=10)
    vernier_divisions: int = Field(default=50, gt=0, le=200)
    pitch_mm: float = Field(default=0.5, gt=0, le=10)
    thimble_divisions: int = Field(default=50, gt=0, le=200)
    max_range_mm: float | None = Field(default=None, gt=0, le=1000)
    # Optional solution-calorimetry specification (ignored by other
    # investigations). Nothing is assumed: every value comes from the
    # client or stays unset until the group enters it.
    solution_mass_g: float | None = Field(default=None, gt=0, le=100000)
    specific_heat_capacity_j_g_k: float | None = Field(
        default=None, gt=0, le=100
    )
    calorimeter_heat_capacity_j_k: float = Field(
        default=0.0, ge=0, le=100000
    )
    acid_concentration_mol_l: float | None = Field(
        default=None, gt=0, le=100
    )
    acid_volume_ml: float | None = Field(default=None, gt=0, le=100000)
    base_concentration_mol_l: float | None = Field(
        default=None, gt=0, le=100
    )
    base_volume_ml: float | None = Field(default=None, gt=0, le=100000)


class GroupAttemptSubmitRequest(BaseModel):
    reason: str | None = Field(default=None, max_length=120)


class SimulationRecordRequest(BaseModel):
    simulated_period_s: float = Field(gt=0, le=100)
    simulation_version: str = Field(min_length=1, max_length=120)
    observations: list[float] = Field(default_factory=list, max_length=200)


def _handle(exc: Exception) -> HTTPException:
    if isinstance(exc, NotFoundError):
        return HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))
    if isinstance(exc, PermissionDeniedError):
        return HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc))
    if isinstance(exc, (ConflictError, InvalidStateTransitionError)):
        return HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc))
    if isinstance(exc, ValueError):
        return HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(exc),
        )
    return HTTPException(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        detail="An unexpected error occurred.",
    )


@router.post("", status_code=status.HTTP_201_CREATED)
def create_or_get_attempt(
    payload: GroupAttemptCreateRequest | None = Body(default=None),
    actor: Actor = Depends(get_current_actor),
    unit_of_work: UnitOfWork = Depends(get_unit_of_work),
) -> dict:
    payload = payload or GroupAttemptCreateRequest()
    service = GroupAttemptApplicationService(unit_of_work)
    try:
        return service.create_or_get(
            actor,
            group_id=payload.group_id,
            title=payload.title,
            length_m=payload.length_m,
            gravity_m_s2=payload.gravity_m_s2,
            release_angle_deg=payload.release_angle_deg,
            instrument=payload.instrument,
            unit=payload.unit,
            zero_error_mm=payload.zero_error_mm,
            main_scale_division_mm=payload.main_scale_division_mm,
            vernier_divisions=payload.vernier_divisions,
            pitch_mm=payload.pitch_mm,
            thimble_divisions=payload.thimble_divisions,
            max_range_mm=payload.max_range_mm,
            solution_mass_g=payload.solution_mass_g,
            specific_heat_capacity_j_g_k=(
                payload.specific_heat_capacity_j_g_k
            ),
            calorimeter_heat_capacity_j_k=(
                payload.calorimeter_heat_capacity_j_k
            ),
            acid_concentration_mol_l=payload.acid_concentration_mol_l,
            acid_volume_ml=payload.acid_volume_ml,
            base_concentration_mol_l=payload.base_concentration_mol_l,
            base_volume_ml=payload.base_volume_ml,
        )
    except Exception as exc:
        raise _handle(exc) from exc


@router.get("/{attempt_id}")
def get_attempt(
    attempt_id: UUID,
    actor: Actor = Depends(get_current_actor),
    unit_of_work: UnitOfWork = Depends(get_unit_of_work),
) -> dict:
    service = GroupAttemptApplicationService(unit_of_work)
    try:
        return service.get_attempt(actor, attempt_id)
    except Exception as exc:
        raise _handle(exc) from exc


@router.post("/{attempt_id}/submit")
def submit_attempt(
    attempt_id: UUID,
    payload: GroupAttemptSubmitRequest | None = Body(default=None),
    actor: Actor = Depends(get_current_actor),
    unit_of_work: UnitOfWork = Depends(get_unit_of_work),
) -> dict:
    payload = payload or GroupAttemptSubmitRequest()
    service = GroupAttemptApplicationService(unit_of_work)
    try:
        view, created = service.submit(actor, attempt_id, payload.reason)
    except Exception as exc:
        raise _handle(exc) from exc

    return {
        **view,
        "submitted_now": created,
    }


@router.post("/{attempt_id}/resume")
def resume_attempt(
    attempt_id: UUID,
    actor: Actor = Depends(get_current_actor),
    unit_of_work: UnitOfWork = Depends(get_unit_of_work),
) -> dict:
    """Return the current attempt state; evidence is never rewound.

    After a returned-for-correction decision the experiment is already
    IN_PROGRESS with a new revision; this endpoint simply reports the
    current, authoritative state.
    """
    service = GroupAttemptApplicationService(unit_of_work)
    try:
        return service.get_attempt(actor, attempt_id)
    except Exception as exc:
        raise _handle(exc) from exc


@router.post("/{attempt_id}/simulation", status_code=status.HTTP_201_CREATED)
def record_simulation(
    attempt_id: UUID,
    payload: SimulationRecordRequest,
    actor: Actor = Depends(get_current_actor),
    unit_of_work: UnitOfWork = Depends(get_unit_of_work),
) -> dict:
    service = PendulumExperimentService(unit_of_work)
    try:
        experiment = service.record_simulation(
            attempt_id,
            actor,
            simulated_period_s=payload.simulated_period_s,
            simulation_version=payload.simulation_version,
            observations=tuple(payload.observations),
        )
    except Exception as exc:
        raise _handle(exc) from exc

    return {
        "attempt_id": str(experiment.experiment_id),
        "revision_number": experiment.revision_number,
        "simulation": {
            "simulated_period_s": experiment.simulation.simulated_period_s,
            "simulation_version": experiment.simulation.simulation_version,
            "created_at": experiment.simulation.created_at.isoformat(),
        },
    }
