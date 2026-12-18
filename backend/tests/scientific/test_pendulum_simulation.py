"""Tests for the large-angle pendulum simulation."""

import math

import pytest

from app.scientific_engine.pendulum.calculations import calculate_period
from app.scientific_engine.pendulum.simulation import simulate_period


def test_small_amplitude_approaches_theoretical_period():
    theory = calculate_period(1.0)
    simulated = simulate_period(1.0, amplitude_deg=0.5)["period_s"]

    assert simulated == pytest.approx(theory, rel=1e-4)


def test_larger_amplitude_increases_period():
    small = simulate_period(1.0, amplitude_deg=5)["period_s"]
    large = simulate_period(1.0, amplitude_deg=45)["period_s"]

    assert large > small


def test_simulation_matches_series_correction():
    amplitude_deg = 15.0
    theta = math.radians(amplitude_deg)
    theory = calculate_period(1.0)
    expected = theory * (
        1
        + theta**2 / 16
        + 11 * theta**4 / 3072
        + 173 * theta**6 / 737280
    )

    simulated = simulate_period(1.0, amplitude_deg=amplitude_deg)["period_s"]

    assert simulated == pytest.approx(expected, rel=1e-3)


def test_period_scales_with_square_root_of_length():
    one_metre = simulate_period(1.0, amplitude_deg=10)["period_s"]
    four_metres = simulate_period(4.0, amplitude_deg=10)["period_s"]

    assert four_metres == pytest.approx(2 * one_metre, rel=1e-3)


def test_invalid_parameters_are_rejected():
    with pytest.raises(ValueError):
        simulate_period(0, amplitude_deg=10)

    with pytest.raises(ValueError):
        simulate_period(1.0, amplitude_deg=0)

    with pytest.raises(ValueError):
        simulate_period(1.0, amplitude_deg=90)

    with pytest.raises(ValueError):
        simulate_period(1.0, amplitude_deg=10, step_seconds=0.5)
