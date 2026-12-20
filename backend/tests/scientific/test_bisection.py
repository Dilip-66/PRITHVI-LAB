"""Reference-case tests for the Bisection Method engine and parser.

Roots are checked against analytically known values, and every bound is
checked against the guaranteed error estimate rather than against the
engine's own output.
"""

from decimal import Decimal

import pytest

from app.scientific_engine.bisection import (
    BisectionError,
    ExpressionError,
    SafeExpression,
    solve_bisection,
)


def test_known_cubic_root_converges():
    # x^3 - x - 2 = 0 has its real root at about 1.5213797068.
    result = solve_bisection("x**3 - x - 2", 1, 2, 0.001, 100)

    assert result["converged"] is True
    assert result["convergence_status"] == "converged"
    assert result["termination_reason"] == "tolerance_reached"
    assert abs(result["root"] - Decimal("1.5213797")) <= Decimal("0.001")
    assert result["error_estimate"] <= Decimal("0.001")
    assert abs(result["residual"]) < Decimal("0.01")


def test_known_square_root():
    # x^2 - 2 = 0 on [1, 2] -> sqrt(2).
    result = solve_bisection("x**2 - 2", 1, 2, 1e-9, 100)
    assert abs(result["root"] - Decimal(2).sqrt()) <= Decimal("1e-9")


def test_negative_and_positive_endpoints():
    # f(x) = x + 1 on [-3, 0]: f(-3) = -2 < 0, f(0) = 1 > 0.
    result = solve_bisection("x + 1", -3, 0, 0.0001, 100)
    assert result["converged"] is True
    assert abs(result["root"] - Decimal(-1)) <= Decimal("0.0001")


def test_endpoint_is_a_root():
    result = solve_bisection("x - 1", 1, 2, 0.01, 10)
    assert result["root"] == Decimal(1)
    assert result["termination_reason"] == "endpoint_root"
    assert result["residual"] == 0
    assert result["iterations"] == []


def test_same_sign_interval_is_rejected():
    with pytest.raises(BisectionError, match="opposite signs"):
        solve_bisection("x**2 + 1", -1, 1, 0.01, 10)


def test_reversed_or_degenerate_interval_is_rejected():
    with pytest.raises(BisectionError, match="a < b"):
        solve_bisection("x", 2, 1, 0.01, 10)
    with pytest.raises(BisectionError, match="a < b"):
        solve_bisection("x", 1, 1, 0.01, 10)


def test_zero_tolerance_is_rejected():
    with pytest.raises(BisectionError, match="tolerance"):
        solve_bisection("x - 0.5", 0, 1, 0, 10)
    with pytest.raises(BisectionError, match="tolerance"):
        solve_bisection("x - 0.5", 0, 1, -1, 10)


def test_iteration_limit_is_validated():
    with pytest.raises(BisectionError, match="max_iterations"):
        solve_bisection("x - 0.5", 0, 1, 0.01, 0)
    with pytest.raises(BisectionError, match="max_iterations"):
        solve_bisection("x - 0.5", 0, 1, 0.01, 1.5)


def test_max_iterations_reached_is_reported_honestly():
    result = solve_bisection("x**3 - x - 2", 1, 2, 1e-30, 3)
    assert result["converged"] is False
    assert result["convergence_status"] == "max_iterations_reached"
    assert result["termination_reason"] == "max_iterations"
    assert result["iterations_used"] == 3
    assert result["error_estimate"] > Decimal("1e-30")


def test_iteration_table_preserves_every_step():
    result = solve_bisection("x**3 - x - 2", 1, 2, 0.01, 100)
    rows = result["iterations"]

    assert len(rows) == result["iterations_used"]
    for index, row in enumerate(rows, start=1):
        assert row["iteration"] == index
        assert row["left_endpoint"] < row["midpoint"] < row["right_endpoint"]
        assert row["midpoint"] == (
            row["left_endpoint"] + row["right_endpoint"]
        ) / 2
        assert row["interval_width"] == (
            row["right_endpoint"] - row["left_endpoint"]
        )
        assert row["error_estimate"] == row["interval_width"] / 2
        # The bracket keeps its sign change.
        assert row["f_left"] * row["f_right"] < 0

    # Each bracket is half of the previous one.
    for previous, current in zip(rows, rows[1:]):
        assert current["interval_width"] == previous["interval_width"] / 2


def test_exact_root_at_midpoint_stops_immediately():
    # f(x) = x - 0.5 on [0, 1]: first midpoint is exactly the root.
    result = solve_bisection("x - 0.5", 0, 1, 1e-12, 100)
    assert result["termination_reason"] == "exact_root"
    assert result["root"] == Decimal("0.5")
    assert result["iterations_used"] == 1


def test_decimal_precision_near_tenth():
    result = solve_bisection("x - 0.1", 0, 1, 1e-20, 100)
    assert abs(result["root"] - Decimal("0.1")) <= Decimal("1e-20")


@pytest.mark.parametrize(
    "expression",
    [
        "",
        "   ",
        "x +",
        "x; x",
        "x ** 2 if x > 0 else 0",
        "[x for x in range(3)]",
        "lambda x: x",
        "x.real",
        "x.__class__",
        "__import__('os').system('ls')",
        "open('secret')",
    ],
)
def test_invalid_expressions_are_rejected(expression):
    with pytest.raises(ExpressionError):
        SafeExpression.parse(expression)


@pytest.mark.parametrize("name", ["gamma", "factorial", "rand", "system"])
def test_unsupported_functions_are_rejected(name):
    with pytest.raises(ExpressionError, match="Unsupported function"):
        SafeExpression.parse(f"{name}(x)")


def test_supported_functions_evaluate():
    expression = SafeExpression.parse("sin(x) + cos(x) + sqrt(x) + exp(x)")
    value = expression.evaluate(Decimal("1"))
    # sin(1) + cos(1) + sqrt(1) + exp(1) = 0.8415 + 0.5403 + 1 + 2.7183
    assert float(value) == pytest.approx(5.10, abs=0.01)


def test_too_long_and_too_complex_expressions_are_rejected():
    with pytest.raises(ExpressionError, match="too long"):
        SafeExpression.parse("x + " * 60 + "x")
    with pytest.raises(ExpressionError, match="nested"):
        SafeExpression.parse("-" * 45 + "x")


def test_exponent_is_bounded():
    with pytest.raises(ExpressionError, match="Exponents"):
        SafeExpression.parse("x ** 100000").evaluate(2)


def test_division_by_zero_is_reported():
    with pytest.raises(ExpressionError, match="Division by zero"):
        SafeExpression.parse("1 / x").evaluate(0)


def test_domain_errors_are_reported():
    with pytest.raises(ExpressionError, match="sqrt"):
        SafeExpression.parse("sqrt(x)").evaluate(-1)
    with pytest.raises(ExpressionError, match="log"):
        SafeExpression.parse("log(x)").evaluate(0)
