"""Pendulum experiment API routes.

Exposes the deterministic scientific engine over HTTP so the virtual lab can
compute theory, simulation and experimental statistics for a simple pendulum.
No database access is required by these endpoints.
"""

from typing import Any

from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel, Field

from app.scientific_engine.pendulum.calculations import (
    DEFAULT_GRAVITY,
    calculate_frequency,
    calculate_period,
)
from app.scientific_engine.pendulum.comparison import compare_pendulum_periods
from app.scientific_engine.pendulum.experimental import (
    calculate_experimental_results,
)
from app.scientific_engine.pendulum.simulation import simulate_period

router = APIRouter(tags=["Pendulum"])

UNPROCESSABLE_CONTENT = 422


class PendulumRequest(BaseModel):
    length_m: float = Field(gt=0, le=100, description="Pendulum length in metres.")
    gravity_m_s2: float = Field(
        default=DEFAULT_GRAVITY,
        gt=0,
        le=100,
        description="Gravitational acceleration in m/s².",
    )
    amplitude_deg: float = Field(
        default=15.0,
        gt=0,
        lt=90,
        description="Release angle in degrees.",
    )


class PendulumSimulateRequest(PendulumRequest):
    trial_times_s: list[float] | None = Field(
        default=None,
        description="Measured time in seconds for each trial.",
    )
    oscillations_per_trial: int = Field(
        default=10,
        gt=0,
        le=200,
        description="Oscillations counted in each trial.",
    )


def _build_payload(
    length_m: float,
    gravity_m_s2: float,
    amplitude_deg: float,
    trial_times_s: list[float] | None,
    oscillations_per_trial: int,
) -> dict[str, Any]:
    try:
        theoretical_period = calculate_period(length_m, gravity_m_s2)
        theoretical_frequency = calculate_frequency(theoretical_period)
        simulation = simulate_period(length_m, gravity_m_s2, amplitude_deg)

        experiment = None
        experimental_period = None

        if trial_times_s:
            experiment = calculate_experimental_results(
                trial_times_s,
                oscillations_per_trial,
            )
            experimental_period = experiment["average_period_s"]

        comparison = compare_pendulum_periods(
            theoretical_period,
            simulated_period_s=simulation["period_s"],
            experimental_period_s=experimental_period,
        )
    except ValueError as error:
        raise HTTPException(
            status_code=UNPROCESSABLE_CONTENT,
            detail=str(error),
        ) from error

    return {
        "inputs": {
            "length_m": float(length_m),
            "gravity_m_s2": float(gravity_m_s2),
            "amplitude_deg": float(amplitude_deg),
            "oscillations_per_trial": oscillations_per_trial,
        },
        "theory": {
            "period_s": theoretical_period,
            "frequency_hz": theoretical_frequency,
            "model": "T = 2π√(L/g)",
        },
        "simulation": simulation,
        "experiment": experiment,
        "comparison": comparison,
    }


@router.post("/simulate")
def pendulum_simulate(payload: PendulumSimulateRequest) -> dict[str, Any]:
    """Run theory, large-angle simulation and optional trial statistics."""

    return _build_payload(
        length_m=payload.length_m,
        gravity_m_s2=payload.gravity_m_s2,
        amplitude_deg=payload.amplitude_deg,
        trial_times_s=payload.trial_times_s,
        oscillations_per_trial=payload.oscillations_per_trial,
    )


@router.post("/theory")
def pendulum_theory(payload: PendulumRequest) -> dict[str, Any]:
    """Compute the small-angle theoretical period and frequency."""

    try:
        period = calculate_period(payload.length_m, payload.gravity_m_s2)
        frequency = calculate_frequency(period)
    except ValueError as error:
        raise HTTPException(
            status_code=UNPROCESSABLE_CONTENT,
            detail=str(error),
        ) from error

    return {
        "length_m": payload.length_m,
        "gravity_m_s2": payload.gravity_m_s2,
        "period_s": period,
        "frequency_hz": frequency,
        "model": "T = 2π√(L/g)",
    }
