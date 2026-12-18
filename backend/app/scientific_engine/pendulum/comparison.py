
import math
from typing import Any


def _validate_period(value: object, field_name: str) -> float:
    """Validate a positive, finite numeric period and normalize it to float."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{field_name} must be a number.")

    try:
        is_finite = math.isfinite(value)
    except (OverflowError, TypeError):
        raise ValueError(
            f"{field_name} must be a positive finite number."
        ) from None

    if not is_finite or value <= 0:
        raise ValueError(
            f"{field_name} must be a positive finite number."
        )

    return float(value)


def _build_comparison(
    source: str,
    period_s: float | None,
    theoretical_period_s: float,
) -> dict[str, Any]:
    """Build a source-specific comparison against the theoretical reference."""
    if period_s is None:
        return {
            "source": source,
            "available": False,
            "period_s": None,
            "absolute_difference_s": None,
            "percentage_error_percent": None,
        }

    absolute_difference = abs(period_s - theoretical_period_s)

    percentage_error = (
        absolute_difference / theoretical_period_s
    ) * 100

    if not math.isfinite(absolute_difference):
        raise ValueError(
            f"{source.capitalize()} absolute difference is outside "
            "the supported numeric range."
        )

    if not math.isfinite(percentage_error):
        raise ValueError(
            f"{source.capitalize()} percentage error is outside "
            "the supported numeric range."
        )

    return {
        "source": source,
        "available": True,
        "period_s": period_s,
        "absolute_difference_s": absolute_difference,
        "percentage_error_percent": percentage_error,
    }


def compare_pendulum_periods(
    theoretical_period_s: float,
    simulated_period_s: float | None = None,
    experimental_period_s: float | None = None,
) -> dict[str, Any]:
    """
    Compare simulated and experimental pendulum periods with theory.

    The theoretical period is the required reference. Simulation and
    experimental periods are independent optional observations.

    This function does not modify or replace any source measurement.
    Percentage error is calculated relative to the theoretical period.

    Args:
        theoretical_period_s: Theoretical period in seconds.
        simulated_period_s: Period produced by the virtual simulation.
        experimental_period_s: Period calculated from physical measurements.

    Returns:
        A dictionary containing the theoretical reference and two
        independent source comparisons.

    Raises:
        ValueError: If a supplied period is not positive, finite, numeric,
            or if a calculated comparison result is non-finite.
    """
    theory = _validate_period(
        theoretical_period_s,
        "Theoretical period",
    )

    simulation = (
        None
        if simulated_period_s is None
        else _validate_period(simulated_period_s, "Simulated period")
    )

    experiment = (
        None
        if experimental_period_s is None
        else _validate_period(experimental_period_s, "Experimental period")
    )

    return {
        "reference": {
            "source": "theoretical",
            "period_s": theory,
        },
        "comparisons": {
            "simulation": _build_comparison(
                "simulation",
                simulation,
                theory,
            ),
            "experiment": _build_comparison(
                "experiment",
                experiment,
                theory,
            ),
        },
    }
