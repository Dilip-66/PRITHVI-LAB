"""Reference-case tests for the measurement scientific engine.

Expected values are worked by hand from the standard formulas so the
engine is checked against known-good numbers, not against itself.
"""

from decimal import Decimal

import pytest

from app.scientific_engine.measurement import (
    MeasurementError,
    corrected_reading,
    micrometer_least_count,
    micrometer_observed,
    summarize_readings,
    to_mm,
    vernier_least_count,
    vernier_observed,
    zero_correction,
)


# ---------------------------------------------------------------- #
# Least counts
# ---------------------------------------------------------------- #


def test_vernier_least_count_50_divisions():
    # 1 mm main-scale division / 50 vernier divisions = 0.02 mm.
    assert vernier_least_count(1, 50) == Decimal("0.02")


def test_vernier_least_count_10_divisions():
    assert vernier_least_count(1, 10) == Decimal("0.1")


def test_micrometer_least_count_half_mm_pitch():
    # 0.50 mm pitch / 50 thimble divisions = 0.01 mm.
    assert micrometer_least_count(0.5, 50) == Decimal("0.01")


def test_micrometer_least_count_100_divisions():
    assert micrometer_least_count(0.5, 100) == Decimal("0.005")


@pytest.mark.parametrize(
    "call",
    [
        lambda: vernier_least_count(0, 50),
        lambda: vernier_least_count(1, 0),
        lambda: vernier_least_count(1, -2),
        lambda: micrometer_least_count(0, 50),
        lambda: micrometer_least_count(0.5, 0),
    ],
)
def test_least_count_rejects_non_positive_specifications(call):
    with pytest.raises(MeasurementError):
        call()


# ---------------------------------------------------------------- #
# Vernier readings
# ---------------------------------------------------------------- #


def test_vernier_observed_reading():
    # Main 24 mm + 43 x 0.02 mm = 24.86 mm.
    assert vernier_observed(24, 43) == Decimal("24.86")


def test_vernier_observed_zero_division_is_main_scale_only():
    assert vernier_observed(12.5, 0) == Decimal("12.50")


def test_vernier_positive_zero_error_is_subtracted():
    observed = vernier_observed(24, 43)  # 24.86
    assert corrected_reading(observed, Decimal("0.04")) == Decimal("24.82")


def test_vernier_negative_zero_error_is_added():
    observed = vernier_observed(24, 43)  # 24.86
    assert corrected_reading(observed, Decimal("-0.04")) == Decimal("24.90")


def test_zero_correction_is_opposite_of_zero_error():
    assert zero_correction(Decimal("0.04")) == Decimal("-0.04")
    assert zero_correction(Decimal("-0.04")) == Decimal("0.04")
    assert zero_correction(0) == Decimal("0")


def test_vernier_no_float_artifacts():
    # 0.1 + 0.2 style float errors must not leak into displayed values.
    observed = vernier_observed(Decimal("0.3"), 1, main_scale_division_mm=1, vernier_divisions=10)
    assert str(observed) == "0.4"


@pytest.mark.parametrize("division", [-1, 51, 100])
def test_vernier_rejects_out_of_range_division(division):
    with pytest.raises(MeasurementError):
        vernier_observed(10, division, vernier_divisions=50)


def test_vernier_rejects_negative_main_scale():
    with pytest.raises(MeasurementError):
        vernier_observed(-1, 10)


def test_vernier_rejects_non_integer_division():
    with pytest.raises(MeasurementError):
        vernier_observed(10, 1.5)  # type: ignore[arg-type]


# ---------------------------------------------------------------- #
# Micrometer readings
# ---------------------------------------------------------------- #


def test_micrometer_observed_reading():
    # Sleeve 5.5 mm + 32 x 0.01 mm = 5.82 mm.
    assert micrometer_observed(5.5, 32) == Decimal("5.82")


def test_micrometer_positive_zero_error_is_subtracted():
    observed = micrometer_observed(5.5, 32)  # 5.82
    assert corrected_reading(observed, Decimal("0.02")) == Decimal("5.80")


def test_micrometer_negative_zero_error_is_added():
    observed = micrometer_observed(5.5, 32)  # 5.82
    assert corrected_reading(observed, Decimal("-0.02")) == Decimal("5.84")


def test_micrometer_rejects_out_of_range_thimble():
    with pytest.raises(MeasurementError):
        micrometer_observed(5.0, 50, thimble_divisions=50)


# ---------------------------------------------------------------- #
# Units
# ---------------------------------------------------------------- #


def test_supported_unit_conversion():
    assert to_mm(2.4, "cm") == Decimal("24")
    assert to_mm(24, "mm") == Decimal("24")


def test_unsupported_unit_is_rejected():
    with pytest.raises(MeasurementError):
        to_mm(1, "inch")


# ---------------------------------------------------------------- #
# Repeated readings and statistics
# ---------------------------------------------------------------- #


def test_mean_and_spread_of_repeated_readings():
    readings = [Decimal("24.82"), Decimal("24.84"), Decimal("24.83")]
    summary = summarize_readings(readings, resolution_mm=Decimal("0.02"))

    assert summary["count"] == 3
    assert summary["mean_mm"] == Decimal("24.83")
    # Sample standard deviation of the three values is exactly 0.01 mm.
    assert summary["standard_deviation_mm"] == Decimal("0.01")
    assert summary["standard_error_mm"] is not None
    assert summary["combined_uncertainty_mm"] is not None


def test_single_reading_has_no_spread_fields():
    summary = summarize_readings([Decimal("5.80")], resolution_mm=Decimal("0.01"))
    assert summary["count"] == 1
    assert summary["mean_mm"] == Decimal("5.80")
    assert summary["standard_deviation_mm"] is None
    assert summary["standard_error_mm"] is None


def test_identical_readings_have_zero_spread():
    summary = summarize_readings(
        ["12.00", "12.00", "12.00"], resolution_mm=Decimal("0.02")
    )
    assert summary["mean_mm"] == Decimal("12")
    assert summary["standard_deviation_mm"] == 0


def test_summary_requires_at_least_one_reading():
    with pytest.raises(MeasurementError):
        summarize_readings([], resolution_mm=Decimal("0.01"))
