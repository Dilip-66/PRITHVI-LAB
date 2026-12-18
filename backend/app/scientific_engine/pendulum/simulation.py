"""Numerical simulation of a simple pendulum beyond the small-angle limit."""

import math

from app.scientific_engine.pendulum.calculations import DEFAULT_GRAVITY


DEFAULT_STEP_SECONDS = 0.001
_ZERO_CROSSING_TOLERANCE = 1e-9


def _validate_amplitude(amplitude_deg: float) -> float:
    if isinstance(amplitude_deg, bool) or not isinstance(amplitude_deg, (int, float)):
        raise ValueError("Amplitude must be a number.")

    if not math.isfinite(amplitude_deg):
        raise ValueError("Amplitude must be a finite number.")

    if amplitude_deg <= 0:
        raise ValueError("Amplitude must be greater than zero degrees.")

    if amplitude_deg >= 90:
        raise ValueError("Amplitude must be less than 90 degrees.")

    return math.radians(float(amplitude_deg))


def _validate_positive(value: float, name: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{name} must be a number.")

    if not math.isfinite(value) or value <= 0:
        raise ValueError(f"{name} must be a positive finite number.")

    return float(value)


def simulate_period(
    length_m: float,
    gravity_m_s2: float = DEFAULT_GRAVITY,
    amplitude_deg: float = 15.0,
    step_seconds: float = DEFAULT_STEP_SECONDS,
) -> dict[str, float]:
    """
    Integrate the exact pendulum equation d²θ/dt² = -(g/L)·sin(θ).

    The integration uses fourth-order Runge-Kutta and measures a full period
    from the release point to the fourth zero crossing. Returns the simulated
    period together with the amplitude and integration step used.
    """

    length = _validate_positive(length_m, "Pendulum length")
    gravity = _validate_positive(gravity_m_s2, "Gravitational acceleration")
    amplitude = _validate_amplitude(amplitude_deg)
    step = _validate_positive(step_seconds, "Integration step")

    if step > 0.01:
        raise ValueError("Integration step must not exceed 0.01 seconds.")

    omega_squared = gravity / length

    def acceleration(theta: float) -> float:
        return -omega_squared * math.sin(theta)

    theta = amplitude
    omega = 0.0
    time = 0.0
    quarter_period = None
    maximum_steps = 10_000_000
    steps = 0

    while quarter_period is None:
        previous_theta = theta
        previous_time = time

        k1_theta = omega
        k1_omega = acceleration(theta)
        k2_theta = omega + 0.5 * step * k1_omega
        k2_omega = acceleration(theta + 0.5 * step * k1_theta)
        k3_theta = omega + 0.5 * step * k2_omega
        k3_omega = acceleration(theta + 0.5 * step * k2_theta)
        k4_theta = omega + step * k3_omega
        k4_omega = acceleration(theta + step * k3_theta)

        theta += (step / 6.0) * (k1_theta + 2 * k2_theta + 2 * k3_theta + k4_theta)
        omega += (step / 6.0) * (k1_omega + 2 * k2_omega + 2 * k3_omega + k4_omega)
        time += step
        steps += 1

        if steps > maximum_steps:
            raise ValueError("Simulation did not converge within the step budget.")

        if theta <= 0 < previous_theta:
            span = previous_theta
            fraction = span / (span - theta) if span - theta else 0.0
            quarter_period = previous_time + fraction * step
            if quarter_period <= _ZERO_CROSSING_TOLERANCE:
                raise ValueError("Simulated period is outside the supported range.")

    period = 4.0 * quarter_period

    if not math.isfinite(period) or period <= 0:
        raise ValueError("The simulated period is outside the supported numeric range.")

    return {
        "period_s": period,
        "amplitude_deg": float(amplitude_deg),
        "step_seconds": step,
    }
