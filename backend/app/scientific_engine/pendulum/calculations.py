
import math


DEFAULT_GRAVITY = 9.81


def _validate_positive_finite_number(value: object, name: str) -> float:
    """Validate and return a positive, finite integer or float."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{name} must be a number.")

    try:
        is_finite = math.isfinite(value)
    except (OverflowError, TypeError):
        raise ValueError(f"{name} must be a positive finite number.") from None

    if not is_finite or value <= 0:
        raise ValueError(f"{name} must be a positive finite number.")

    return float(value)


def calculate_period(
    length_m: float,
    gravity_m_s2: float = DEFAULT_GRAVITY,
) -> float:
    """
    Calculate the theoretical time period of a simple pendulum.

    This uses the small-angle approximation:
        T = 2π √(L / g)

    Args:
        length_m: Pendulum length in metres.
        gravity_m_s2: Gravitational acceleration in m/s².

    Returns:
        Time period in seconds.

    Raises:
        ValueError: If an input is invalid or the result is non-finite.
    """
    length = _validate_positive_finite_number(length_m, "Pendulum length")
    gravity = _validate_positive_finite_number(
        gravity_m_s2,
        "Gravitational acceleration",
    )

    period = 2 * math.pi * math.sqrt(length / gravity)

    if not math.isfinite(period):
        raise ValueError("The calculated period is outside the supported numeric range.")

    return period


def calculate_frequency(period_s: float) -> float:
    """
    Calculate frequency from time period.

    Args:
        period_s: Time period in seconds.

    Returns:
        Frequency in hertz.

    Raises:
        ValueError: If the input is invalid or the result is non-finite.
    """
    period = _validate_positive_finite_number(period_s, "Time period")

    try:
        frequency = 1 / period
    except OverflowError:
        raise ValueError("The calculated frequency is outside the supported numeric range.") from None

    if not math.isfinite(frequency):
        raise ValueError("The calculated frequency is outside the supported numeric range.")

    return frequency
