
import math
from statistics import mean, stdev
from typing import Any

from app.scientific_engine.pendulum.calculations import (
    calculate_frequency,
)


def calculate_trial_period(
    measured_time_s: float,
    oscillations: int,
) -> float:
    """Calculate the period from the time for multiple oscillations."""

    if (
        isinstance(measured_time_s, bool)
        or not isinstance(measured_time_s, (int, float))
    ):
        raise ValueError("Measured time must be a number.")

    if not math.isfinite(measured_time_s) or measured_time_s <= 0:
        raise ValueError("Measured time must be positive and finite.")

    if isinstance(oscillations, bool) or not isinstance(oscillations, int):
        raise ValueError("Oscillations must be a whole number.")

    if oscillations <= 0:
        raise ValueError("Oscillations must be greater than zero.")

    return measured_time_s / oscillations


def calculate_experimental_results(
    trial_times_s: list[float] | tuple[float, ...],
    oscillations_per_trial: int,
) -> dict[str, Any]:
    """
    Calculate experimental period, frequency, and repeatability statistics.

    Standard deviation uses the sample formula (n - 1).
    Standard error describes uncertainty in the estimated mean due to
    trial-to-trial variation. It does not include systematic errors.
    """

    if not isinstance(trial_times_s, (list, tuple)) or not trial_times_s:
        raise ValueError("At least one trial measurement is required.")

    periods = [
        calculate_trial_period(time_s, oscillations_per_trial)
        for time_s in trial_times_s
    ]

    average_period = mean(periods)
    frequency = calculate_frequency(average_period)

    if len(periods) >= 2:
        standard_deviation = stdev(periods)
        standard_error = standard_deviation / math.sqrt(len(periods))
        relative_uncertainty_percent = (
            standard_error / average_period
        ) * 100
    else:
        standard_deviation = None
        standard_error = None
        relative_uncertainty_percent = None

    return {
        "trial_periods_s": periods,
        "average_period_s": average_period,
        "frequency_hz": frequency,
        "number_of_trials": len(periods),
        "standard_deviation_s": standard_deviation,
        "standard_error_s": standard_error,
        "relative_uncertainty_percent": relative_uncertainty_percent,
    }
