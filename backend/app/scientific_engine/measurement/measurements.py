"""Scientific calculations for precision measurement investigations.

Two instruments are supported:

- Vernier caliper: observed = main scale + coinciding division x least count,
  with least count = main-scale division / vernier divisions.
- Micrometer screw gauge: observed = sleeve scale + thimble division x least
  count, with least count = screw pitch / thimble divisions.

Zero-error sign convention (used consistently everywhere):

- ``zero_error`` is the reading the instrument shows when its jaws/anvils are
  fully closed against each other. A positive zero error means the instrument
  reads *too high*; a negative one means it reads *too low*.
- ``zero_correction`` is the number you *add* to a raw reading to remove that
  offset: ``zero_correction = -zero_error``.
- ``corrected = observed + zero_correction = observed - zero_error``.

All arithmetic is done with :class:`~decimal.Decimal` so displayed values never
pick up binary floating-point artefacts such as ``24.860000000000003``.
"""

from decimal import Decimal, ROUND_HALF_UP

__all__ = [
    "SUPPORTED_UNITS",
    "UNIT_TO_MM",
    "MeasurementError",
    "to_decimal",
    "to_mm",
    "quantize",
    "vernier_least_count",
    "micrometer_least_count",
    "vernier_observed",
    "micrometer_observed",
    "zero_correction",
    "corrected_reading",
    "summarize_readings",
]

# Only length units that convert exactly to millimetres are accepted; the
# instrument scales are engraved in millimetres.
UNIT_TO_MM: dict[str, Decimal] = {
    "mm": Decimal("1"),
    "cm": Decimal("10"),
}
SUPPORTED_UNITS = tuple(UNIT_TO_MM)


class MeasurementError(ValueError):
    """A physically inconsistent or invalid measurement input."""


def to_decimal(value: object, field: str = "value") -> Decimal:
    """Convert a number to an exact Decimal, rejecting bools and NaN/inf."""
    if isinstance(value, bool) or not isinstance(value, (int, float, str, Decimal)):
        raise MeasurementError(f"{field} must be a number.")
    try:
        result = Decimal(str(value))
    except Exception as exc:  # noqa: BLE001 - normalise to our error type
        raise MeasurementError(f"{field} must be a valid number.") from exc
    if not result.is_finite():
        raise MeasurementError(f"{field} must be a finite number.")
    return result


def to_mm(value: object, unit: str, field: str = "value") -> Decimal:
    if unit not in UNIT_TO_MM:
        raise MeasurementError(
            f"Unsupported unit '{unit}'. Use one of: {', '.join(SUPPORTED_UNITS)}."
        )
    return to_decimal(value, field) * UNIT_TO_MM[unit]


def quantize(value: Decimal, step: Decimal) -> Decimal:
    """Round to the nearest multiple of ``step`` (half up), as a scale would."""
    if step <= 0:
        raise MeasurementError("step must be positive.")
    return (value / step).quantize(Decimal("1"), rounding=ROUND_HALF_UP) * step


def vernier_least_count(
    main_scale_division_mm: object,
    vernier_divisions: int,
) -> Decimal:
    """Least count = one main-scale division / number of vernier divisions."""
    msd = to_decimal(main_scale_division_mm, "main_scale_division_mm")
    if msd <= 0:
        raise MeasurementError("main_scale_division_mm must be greater than zero.")
    if isinstance(vernier_divisions, bool) or not isinstance(vernier_divisions, int):
        raise MeasurementError("vernier_divisions must be a whole number.")
    if vernier_divisions <= 0:
        raise MeasurementError("vernier_divisions must be greater than zero.")
    return msd / Decimal(vernier_divisions)


def micrometer_least_count(
    pitch_mm: object,
    thimble_divisions: int,
) -> Decimal:
    """Least count = screw pitch / number of thimble divisions."""
    pitch = to_decimal(pitch_mm, "pitch_mm")
    if pitch <= 0:
        raise MeasurementError("pitch_mm must be greater than zero.")
    if isinstance(thimble_divisions, bool) or not isinstance(thimble_divisions, int):
        raise MeasurementError("thimble_divisions must be a whole number.")
    if thimble_divisions <= 0:
        raise MeasurementError("thimble_divisions must be greater than zero.")
    return pitch / Decimal(thimble_divisions)


def _validate_division(division: int, number_of_divisions: int, name: str) -> int:
    """Validate a scale index. Both scales are numbered 0..n-1."""
    if isinstance(division, bool) or not isinstance(division, int):
        raise MeasurementError(f"{name} must be a whole number.")
    if division < 0 or division > number_of_divisions - 1:
        raise MeasurementError(
            f"{name} must be between 0 and {number_of_divisions - 1} "
            "for this instrument."
        )
    return division


def vernier_observed(
    main_scale_reading_mm: object,
    coinciding_division: int,
    *,
    main_scale_division_mm: object = 1,
    vernier_divisions: int = 50,
) -> Decimal:
    """Observed vernier reading before zero correction."""
    main = to_decimal(main_scale_reading_mm, "main_scale_reading_mm")
    if main < 0:
        raise MeasurementError("main_scale_reading_mm cannot be negative.")
    least_count = vernier_least_count(main_scale_division_mm, vernier_divisions)
    division = _validate_division(
        coinciding_division, vernier_divisions, "coinciding_division"
    )
    return main + Decimal(division) * least_count


def micrometer_observed(
    sleeve_reading_mm: object,
    thimble_division: int,
    *,
    pitch_mm: object = 0.5,
    thimble_divisions: int = 50,
) -> Decimal:
    """Observed micrometer reading before zero correction."""
    sleeve = to_decimal(sleeve_reading_mm, "sleeve_reading_mm")
    if sleeve < 0:
        raise MeasurementError("sleeve_reading_mm cannot be negative.")
    least_count = micrometer_least_count(pitch_mm, thimble_divisions)
    division = _validate_division(
        thimble_division, thimble_divisions, "thimble_division"
    )
    return sleeve + Decimal(division) * least_count


def zero_correction(zero_error_mm: object) -> Decimal:
    """Correction to add to a raw reading: ``-zero_error``."""
    return -to_decimal(zero_error_mm, "zero_error_mm")


def corrected_reading(observed_mm: object, zero_error_mm: object) -> Decimal:
    """Corrected = observed - zero error (raw evidence is never mutated)."""
    return to_decimal(observed_mm, "observed_mm") + zero_correction(zero_error_mm)


def summarize_readings(
    corrected_readings: list[object],
    *,
    resolution_mm: object,
) -> dict:
    """Mean, sample standard deviation and uncertainty of repeated readings.

    Returns ``None`` for the spread fields when fewer than two readings are
    available. The combined standard uncertainty uses a type-A term (standard
    error of the mean) and a type-B rectangular term for the instrument
    resolution (``resolution / sqrt(12)``) added in quadrature.
    """
    if not corrected_readings:
        raise MeasurementError("At least one corrected reading is required.")

    values = [to_decimal(v, "corrected_reading") for v in corrected_readings]
    n = len(values)
    mean_value = sum(values) / Decimal(n)

    if n < 2:
        return {
            "count": n,
            "mean_mm": mean_value,
            "standard_deviation_mm": None,
            "standard_error_mm": None,
            "resolution_mm": to_decimal(resolution_mm, "resolution_mm"),
            "combined_uncertainty_mm": None,
        }

    # Exact Decimal variance keeps displayed values free of float noise.
    variance = sum(
        (value - mean_value) ** 2 for value in values
    ) / Decimal(n - 1)
    stdev = variance.sqrt()
    sem = stdev / Decimal(n).sqrt()
    resolution = to_decimal(resolution_mm, "resolution_mm")
    type_b = resolution / Decimal(12).sqrt()
    combined = (sem * sem + type_b * type_b).sqrt()

    return {
        "count": n,
        "mean_mm": mean_value,
        "standard_deviation_mm": stdev,
        "standard_error_mm": sem,
        "resolution_mm": resolution,
        "combined_uncertainty_mm": combined,
    }
