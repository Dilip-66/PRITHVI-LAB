
import pytest

from app.scientific_engine.pendulum.calculations import (
    calculate_period,
    calculate_frequency,
)


def test_calculate_period_default_gravity():
    result = calculate_period(0.25)

    assert result == pytest.approx(1.003, abs=0.001)


def test_calculate_period_custom_gravity():
    result = calculate_period(1.0, 9.81)

    assert result == pytest.approx(2.006, abs=0.001)


def test_calculate_period_accepts_integer_inputs():
    result = calculate_period(1, 10)

    assert result == pytest.approx(2 * 3.141592653589793 / (10 ** 0.5))


def test_calculate_frequency():
    result = calculate_frequency(2.0)

    assert result == pytest.approx(0.5)


def test_frequency_and_period_are_reciprocal():
    period = calculate_period(0.5)
    frequency = calculate_frequency(period)

    assert period * frequency == pytest.approx(1.0)


@pytest.mark.parametrize(
    "length",
    [
        0,
        -1,
        -0.5,
        float("inf"),
        float("-inf"),
        float("nan"),
    ],
)
def test_invalid_length_values(length):
    with pytest.raises(ValueError):
        calculate_period(length)


@pytest.mark.parametrize(
    "length",
    [
        None,
        "1.0",
        True,
        False,
        1 + 2j,
    ],
)
def test_invalid_length_types(length):
    with pytest.raises(ValueError):
        calculate_period(length)


@pytest.mark.parametrize(
    "gravity",
    [
        0,
        -9.81,
        float("inf"),
        float("-inf"),
        float("nan"),
    ],
)
def test_invalid_gravity_values(gravity):
    with pytest.raises(ValueError):
        calculate_period(1.0, gravity)


@pytest.mark.parametrize(
    "gravity",
    [
        None,
        "9.81",
        True,
        False,
        1 + 2j,
    ],
)
def test_invalid_gravity_types(gravity):
    with pytest.raises(ValueError):
        calculate_period(1.0, gravity)


@pytest.mark.parametrize(
    "period",
    [
        0,
        -1,
        float("inf"),
        float("-inf"),
        float("nan"),
    ],
)
def test_invalid_period_values(period):
    with pytest.raises(ValueError):
        calculate_frequency(period)


@pytest.mark.parametrize(
    "period",
    [
        None,
        "2.0",
        True,
        False,
        1 + 2j,
    ],
)
def test_invalid_period_types(period):
    with pytest.raises(ValueError):
        calculate_frequency(period)


def test_extremely_large_integer_input_is_rejected():
    with pytest.raises(ValueError):
        calculate_period(10**1000)


def test_non_finite_period_result_is_rejected():
    with pytest.raises(ValueError):
        calculate_period(1e308, 1e-308)


def test_non_finite_frequency_result_is_rejected():
    with pytest.raises(ValueError):
        calculate_frequency(5e-324)
