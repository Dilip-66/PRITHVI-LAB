"""Bisection Method engine for classroom investigations.

Given a student-supplied expression f(x) and a bracketing interval
[a, b] with f(a) and f(b) of opposite signs, repeatedly halve the
interval and keep the half that still brackets the root.

Every iteration is preserved in the returned table:

    c_k = (a + b) / 2
    error bound = (b - a) / 2

The error bound is a guaranteed upper bound on |root - c_k| because the
root stays inside the bracket (Bolzano's theorem). No root is ever
fabricated: if the tolerance is not reached within the iteration limit the
status says so and the last midpoint is reported with its bound.
"""

from decimal import Decimal, localcontext

from app.scientific_engine.bisection.expression import (
    DECIMAL_PRECISION,
    SUPPORTED_FUNCTIONS,
    ExpressionError,
    SafeExpression,
)

__all__ = [
    "BisectionError",
    "MAX_ITERATIONS_LIMIT",
    "SOLVE_ASSUMPTIONS",
    "solve_bisection",
    "evaluate_function",
]

MAX_ITERATIONS_LIMIT = 200

SOLVE_ASSUMPTIONS: tuple[str, ...] = (
    "f is continuous on [a, b]; bisection only needs continuity and a sign change.",
    "f(a) and f(b) have opposite signs (or an endpoint is itself a root), so a root exists in the interval by Bolzano's theorem.",
    "The reported error estimate is the guaranteed bound (b - a) / 2, not the unknown true error.",
    "Arithmetic uses Decimal precision; transcendental functions carry double precision.",
)


class BisectionError(ValueError):
    """An invalid interval, tolerance, iteration limit or function."""


def _to_decimal(value: object, field: str) -> Decimal:
    if isinstance(value, bool) or not isinstance(
        value, (int, float, str, Decimal)
    ):
        raise BisectionError(f"{field} must be a number.")
    try:
        number = Decimal(str(value))
    except Exception as exc:  # noqa: BLE001 - normalise to our error type
        raise BisectionError(f"{field} must be a valid number.") from exc
    if not number.is_finite():
        raise BisectionError(f"{field} must be a finite number.")
    return number


def evaluate_function(expression: str, x: object) -> Decimal:
    """Convenience wrapper: parse and evaluate once (raises ExpressionError)."""
    return SafeExpression.parse(expression).evaluate(x)


def solve_bisection(
    expression: str | SafeExpression,
    a: object,
    b: object,
    tolerance: object,
    max_iterations: object,
) -> dict:
    """Run the Bisection Method and return the complete iteration evidence."""
    parsed = (
        expression
        if isinstance(expression, SafeExpression)
        else SafeExpression.parse(expression)
    )
    left = _to_decimal(a, "a")
    right = _to_decimal(b, "b")
    tol = _to_decimal(tolerance, "tolerance")
    if left >= right:
        raise BisectionError("The interval requires a < b.")
    if tol <= 0:
        raise BisectionError("tolerance must be greater than zero.")
    if isinstance(max_iterations, bool) or not isinstance(
        max_iterations, int
    ):
        raise BisectionError("max_iterations must be a whole number.")
    if not 1 <= max_iterations <= MAX_ITERATIONS_LIMIT:
        raise BisectionError(
            f"max_iterations must be between 1 and {MAX_ITERATIONS_LIMIT}."
        )

    with localcontext() as context:
        context.prec = DECIMAL_PRECISION

        f_left = parsed.evaluate(left)
        f_right = parsed.evaluate(right)

        if f_left == 0 or f_right == 0:
            root = left if f_left == 0 else right
            return _result(
                parsed,
                root=root,
                residual=parsed.evaluate(root),
                converged=True,
                convergence_status="converged",
                termination_reason="endpoint_root",
                iterations=[],
                left=left,
                right=right,
                tolerance=tol,
                max_iterations=max_iterations,
            )

        if (f_left > 0) == (f_right > 0):
            raise BisectionError(
                "f(a) and f(b) must have opposite signs (or an endpoint "
                "must be a root); otherwise a root in [a, b] is not "
                "guaranteed."
            )

        iterations: list[dict] = []
        root = Decimal(0)
        converged = False
        status = "max_iterations_reached"
        termination = "max_iterations"

        for iteration in range(1, max_iterations + 1):
            midpoint = (left + right) / 2
            f_mid = parsed.evaluate(midpoint)
            width = right - left
            error = width / 2

            iterations.append(
                {
                    "iteration": iteration,
                    "left_endpoint": left,
                    "right_endpoint": right,
                    "midpoint": midpoint,
                    "f_left": f_left,
                    "f_right": f_right,
                    "f_mid": f_mid,
                    "interval_width": width,
                    "error_estimate": error,
                }
            )

            root = midpoint
            if f_mid == 0:
                converged = True
                status = "converged"
                termination = "exact_root"
                break
            if error <= tol:
                converged = True
                status = "converged"
                termination = "tolerance_reached"
                break

            if (f_left < 0) != (f_mid < 0):
                right = midpoint
                f_right = f_mid
            else:
                left = midpoint
                f_left = f_mid

        return _result(
            parsed,
            root=root,
            residual=parsed.evaluate(root),
            converged=converged,
            convergence_status=status,
            termination_reason=termination,
            iterations=iterations,
            left=left,
            right=right,
            tolerance=tol,
            max_iterations=max_iterations,
        )


def _result(
    expression: SafeExpression,
    *,
    root: Decimal,
    residual: Decimal,
    converged: bool,
    convergence_status: str,
    termination_reason: str,
    iterations: list[dict],
    left: Decimal,
    right: Decimal,
    tolerance: Decimal,
    max_iterations: int,
) -> dict:
    return {
        "expression": expression.source,
        "root": root,
        "residual": residual,
        "absolute_residual": abs(residual),
        "converged": converged,
        "convergence_status": convergence_status,
        "termination_reason": termination_reason,
        "iterations": iterations,
        "iterations_used": len(iterations),
        "final_left": left,
        "final_right": right,
        "final_interval_width": right - left,
        "error_estimate": (right - left) / 2,
        "tolerance": tolerance,
        "max_iterations": max_iterations,
        "supported_functions": SUPPORTED_FUNCTIONS,
        "assumptions": SOLVE_ASSUMPTIONS,
    }
