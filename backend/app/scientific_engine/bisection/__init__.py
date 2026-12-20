"""Bisection Method scientific engine with a safe expression evaluator."""

from .bisection import (
    MAX_ITERATIONS_LIMIT,
    SOLVE_ASSUMPTIONS,
    BisectionError,
    evaluate_function,
    solve_bisection,
)
from .expression import (
    MAX_EXPONENT,
    MAX_EXPRESSION_LENGTH,
    MAX_NODES,
    SUPPORTED_CONSTANTS,
    SUPPORTED_FUNCTIONS,
    ExpressionError,
    SafeExpression,
)

__all__ = [
    "BisectionError",
    "ExpressionError",
    "MAX_EXPONENT",
    "MAX_EXPRESSION_LENGTH",
    "MAX_ITERATIONS_LIMIT",
    "MAX_NODES",
    "SOLVE_ASSUMPTIONS",
    "SUPPORTED_CONSTANTS",
    "SUPPORTED_FUNCTIONS",
    "SafeExpression",
    "evaluate_function",
    "solve_bisection",
]
