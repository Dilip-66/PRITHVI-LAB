
import pytest

from app.scientific_engine.pendulum.experimental import (
    calculate_trial_period,
    calculate_experimental_results,
)


def test_calculate_trial_period():
    assert calculate_trial_period(20.0, 10) == pytest.approx(2.0)


def test_calculate_experimental_results():
    result = calculate_experimental_results(
        [20.1, 20.3, 20.0],
        10,
    )

    assert result["number_of_trials"] == 3
    assert result["trial_periods_s"] == pytest.approx([2.01, 2.03, 2.00])
    assert result["average_period_s"] == pytest.approx(2.0133333333)
    assert result["frequency_hz"] == pytest.approx(1 / 2.0133333333)


@pytest.mark.parametrize(
    ("measured_time", "oscillations"),
    [
        (0, 10),
        (-1, 10),
        (float("inf"), 10),
        (float("nan"), 10),
        (20, 0),
        (20, -1),
        (20, 2.5),
        (True, 10),
        (20, True),
        ("20", 10),
    ],
)
def test_invalid_trial_period(measured_time, oscillations):
    with pytest.raises(ValueError):
        calculate_trial_period(measured_time, oscillations)


def test_empty_trials_are_rejected():
    with pytest.raises(ValueError):
        calculate_experimental_results([], 10)


def test_invalid_trial_is_not_silently_ignored():
    with pytest.raises(ValueError):
        calculate_experimental_results([20.0, -1.0, 21.0], 10)


def test_uncertainty_calculation():
    result = calculate_experimental_results(
        [20.1, 20.3, 20.0],
        10,
    )

    assert result["standard_deviation_s"] == pytest.approx(
        0.015275, abs=0.00001
    )

    assert result["standard_error_s"] == pytest.approx(
        0.008819, abs=0.00001
    )

    assert result["relative_uncertainty_percent"] == pytest.approx(
        0.438, abs=0.001
    )


def test_single_trial_has_undefined_uncertainty():
    result = calculate_experimental_results([20.0], 10)

    assert result["number_of_trials"] == 1
    assert result["standard_deviation_s"] is None
    assert result["standard_error_s"] is None
    assert result["relative_uncertainty_percent"] is None


def test_identical_trials_have_zero_spread():
    result = calculate_experimental_results(
        [20.0, 20.0, 20.0],
        10,
    )

    assert result["standard_deviation_s"] == pytest.approx(0.0)
    assert result["standard_error_s"] == pytest.approx(0.0)
    assert result["relative_uncertainty_percent"] == pytest.approx(0.0)


def test_original_trial_measurements_are_preserved():
    measurements = [20.1, 20.3, 20.0]

    calculate_experimental_results(measurements, 10)

    assert measurements == [20.1, 20.3, 20.0]
