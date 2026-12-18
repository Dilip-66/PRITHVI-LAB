
import pytest

from app.scientific_engine.pendulum.comparison import (
    compare_pendulum_periods,
)


def test_compare_both_sources_with_theory():
    result = compare_pendulum_periods(
        theoretical_period_s=2.0,
        simulated_period_s=2.1,
        experimental_period_s=1.9,
    )

    assert result["reference"] == {
        "source": "theoretical",
        "period_s": 2.0,
    }

    simulation = result["comparisons"]["simulation"]
    assert simulation["source"] == "simulation"
    assert simulation["available"] is True
    assert simulation["period_s"] == pytest.approx(2.1)
    assert simulation["absolute_difference_s"] == pytest.approx(0.1)
    assert simulation["percentage_error_percent"] == pytest.approx(5.0)

    experiment = result["comparisons"]["experiment"]
    assert experiment["source"] == "experiment"
    assert experiment["available"] is True
    assert experiment["period_s"] == pytest.approx(1.9)
    assert experiment["absolute_difference_s"] == pytest.approx(0.1)
    assert experiment["percentage_error_percent"] == pytest.approx(5.0)


def test_exact_matches_have_zero_error():
    result = compare_pendulum_periods(
        theoretical_period_s=2.0,
        simulated_period_s=2.0,
        experimental_period_s=2.0,
    )

    for comparison in result["comparisons"].values():
        assert comparison["absolute_difference_s"] == pytest.approx(0.0)
        assert comparison["percentage_error_percent"] == pytest.approx(0.0)


def test_missing_sources_are_not_treated_as_zero():
    result = compare_pendulum_periods(
        theoretical_period_s=2.0,
    )

    for comparison in result["comparisons"].values():
        assert comparison["available"] is False
        assert comparison["period_s"] is None
        assert comparison["absolute_difference_s"] is None
        assert comparison["percentage_error_percent"] is None


def test_simulation_can_be_missing_while_experiment_is_available():
    result = compare_pendulum_periods(
        theoretical_period_s=2.0,
        experimental_period_s=2.2,
    )

    simulation = result["comparisons"]["simulation"]
    experiment = result["comparisons"]["experiment"]

    assert simulation["available"] is False
    assert experiment["available"] is True
    assert experiment["period_s"] == pytest.approx(2.2)
    assert experiment["percentage_error_percent"] == pytest.approx(10.0)


def test_experiment_can_be_missing_while_simulation_is_available():
    result = compare_pendulum_periods(
        theoretical_period_s=2.0,
        simulated_period_s=1.8,
    )

    simulation = result["comparisons"]["simulation"]
    experiment = result["comparisons"]["experiment"]

    assert simulation["available"] is True
    assert simulation["percentage_error_percent"] == pytest.approx(10.0)
    assert experiment["available"] is False


def test_source_values_are_preserved_independently():
    result = compare_pendulum_periods(
        theoretical_period_s=2.0,
        simulated_period_s=2.1,
        experimental_period_s=1.95,
    )

    assert result["reference"]["period_s"] == pytest.approx(2.0)
    assert result["comparisons"]["simulation"]["period_s"] == pytest.approx(2.1)
    assert result["comparisons"]["experiment"]["period_s"] == pytest.approx(1.95)


@pytest.mark.parametrize(
    "theoretical_period",
    [
        0,
        -1,
        float("inf"),
        float("-inf"),
        float("nan"),
        None,
        "2.0",
        True,
        1 + 2j,
    ],
)
def test_invalid_theoretical_period_is_rejected(theoretical_period):
    with pytest.raises(ValueError):
        compare_pendulum_periods(theoretical_period)


@pytest.mark.parametrize(
    "simulated_period",
    [
        0,
        -1,
        float("inf"),
        float("-inf"),
        float("nan"),
        "2.0",
        True,
        1 + 2j,
    ],
)
def test_invalid_simulated_period_is_rejected(simulated_period):
    with pytest.raises(ValueError):
        compare_pendulum_periods(
            theoretical_period_s=2.0,
            simulated_period_s=simulated_period,
        )


@pytest.mark.parametrize(
    "experimental_period",
    [
        0,
        -1,
        float("inf"),
        float("-inf"),
        float("nan"),
        "2.0",
        True,
        1 + 2j,
    ],
)
def test_invalid_experimental_period_is_rejected(experimental_period):
    with pytest.raises(ValueError):
        compare_pendulum_periods(
            theoretical_period_s=2.0,
            experimental_period_s=experimental_period,
        )


def test_percentage_error_overflow_is_rejected():
    with pytest.raises(ValueError):
        compare_pendulum_periods(
            theoretical_period_s=1e-308,
            simulated_period_s=1e308,
        )


def test_integer_periods_are_supported():
    result = compare_pendulum_periods(
        theoretical_period_s=2,
        simulated_period_s=2,
        experimental_period_s=2,
    )

    assert result["reference"]["period_s"] == pytest.approx(2.0)
