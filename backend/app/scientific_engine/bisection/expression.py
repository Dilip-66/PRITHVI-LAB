"""Safe evaluation of student-supplied mathematical expressions.

Student text is parsed with Python's :mod:`ast` and then evaluated by an
explicit interpreter that only understands a small allowlist of nodes and
functions. Nothing is ever passed to ``eval``/``exec`` and no attribute,
subscript, comprehension, lambda or import can be expressed.

Supported syntax
----------------
- Numbers: integer and decimal literals (``3``, ``0.5``).
- Variable: ``x``.
- Constants: ``pi``, ``e``.
- Operators: ``+ - * / **`` and unary ``+ -``.
- Functions: ``sin cos tan asin acos atan sqrt exp log log10 abs floor ceil``.

Precision strategy: arithmetic (including powers with integral exponents)
is done with :class:`~decimal.Decimal`. Transcendental functions (trig,
exp, log) are evaluated through :mod:`math` because Decimal has no such
functions, then converted back to Decimal; they therefore carry double
precision while rational arithmetic stays Decimal.
"""

import ast
import math
from dataclasses import dataclass
from decimal import (
    Decimal,
    DivisionByZero,
    InvalidOperation,
    Overflow,
    localcontext,
)

__all__ = [
    "ExpressionError",
    "SafeExpression",
    "SUPPORTED_FUNCTIONS",
    "SUPPORTED_CONSTANTS",
    "MAX_EXPRESSION_LENGTH",
    "MAX_NODES",
    "MAX_EXPONENT",
    "DECIMAL_PRECISION",
]

MAX_EXPRESSION_LENGTH = 200
MAX_NODES = 100
MAX_EXPONENT = Decimal(100)
DECIMAL_PRECISION = 50

SUPPORTED_FUNCTIONS: tuple[str, ...] = (
    "sin",
    "cos",
    "tan",
    "asin",
    "acos",
    "atan",
    "sqrt",
    "exp",
    "log",
    "log10",
    "abs",
    "floor",
    "ceil",
)
SUPPORTED_CONSTANTS: dict[str, Decimal] = {
    "pi": Decimal(str(math.pi)),
    "e": Decimal(str(math.e)),
}

_ALLOWED_NODES = (
    ast.Expression,
    ast.BinOp,
    ast.UnaryOp,
    ast.Call,
    ast.Name,
    ast.Load,
    ast.Constant,
    ast.Add,
    ast.Sub,
    ast.Mult,
    ast.Div,
    ast.Pow,
    ast.UAdd,
    ast.USub,
)

_MAX_DEPTH = 40


class ExpressionError(ValueError):
    """The supplied expression is invalid, unsupported or too complex."""


@dataclass(frozen=True)
class SafeExpression:
    """A parsed, validated expression that can be evaluated repeatedly."""

    source: str
    tree: ast.Expression

    @classmethod
    def parse(cls, source: object) -> "SafeExpression":
        if not isinstance(source, str):
            raise ExpressionError("The function must be text.")
        text = source.strip()
        if not text:
            raise ExpressionError("The function cannot be empty.")
        if len(text) > MAX_EXPRESSION_LENGTH:
            raise ExpressionError(
                f"The function is too long (maximum {MAX_EXPRESSION_LENGTH} "
                "characters)."
            )
        try:
            tree = ast.parse(text, mode="eval")
        except SyntaxError as exc:
            raise ExpressionError(
                f"The function is not valid syntax: {exc.msg}."
            ) from exc

        nodes = list(ast.walk(tree))
        if len(nodes) > MAX_NODES:
            raise ExpressionError(
                f"The function is too complex (maximum {MAX_NODES} parts)."
            )
        for node in nodes:
            if not isinstance(node, _ALLOWED_NODES):
                raise ExpressionError(
                    f"Unsupported syntax: {type(node).__name__}. Use numbers, "
                    "x, + - * / **, parentheses and the supported functions."
                )
        _check_depth(tree, 0)
        _validate_names(tree)
        return cls(source=text, tree=tree)

    def evaluate(self, x: object) -> Decimal:
        """Evaluate f(x) for a finite Decimal (or number) x."""
        if isinstance(x, bool) or not isinstance(
            x, (int, float, str, Decimal)
        ):
            raise ExpressionError("x must be a number.")
        value = x if isinstance(x, Decimal) else Decimal(str(x))
        if not value.is_finite():
            raise ExpressionError("x must be finite.")
        with localcontext() as context:
            context.prec = DECIMAL_PRECISION
            try:
                result = _evaluate_node(self.tree.body, value)
            except ExpressionError:
                raise
            except (DivisionByZero, InvalidOperation, Overflow) as exc:
                raise ExpressionError(
                    "The function is undefined for this value "
                    f"(x = {value})."
                ) from exc
        if not result.is_finite():
            raise ExpressionError(
                f"The function does not return a finite value at x = {value}."
            )
        return result


def _check_depth(node: ast.AST, depth: int) -> None:
    if depth > _MAX_DEPTH:
        raise ExpressionError("The function is nested too deeply.")
    for child in ast.iter_child_nodes(node):
        _check_depth(child, depth + 1)


def _validate_names(tree: ast.Expression) -> None:
    """Reject unknown names and functions before any evaluation."""
    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            if (
                not isinstance(node.func, ast.Name)
                or node.func.id not in SUPPORTED_FUNCTIONS
            ):
                name = (
                    node.func.id
                    if isinstance(node.func, ast.Name)
                    else type(node.func).__name__
                )
                raise ExpressionError(
                    f"Unsupported function '{name}'. Supported functions: "
                    + ", ".join(SUPPORTED_FUNCTIONS)
                    + "."
                )
        elif isinstance(node, ast.Name):
            if node.id in SUPPORTED_FUNCTIONS:
                # Validated in its Call context above.
                continue
            if node.id != "x" and node.id not in SUPPORTED_CONSTANTS:
                raise ExpressionError(
                    f"Unknown name '{node.id}'. Use x, pi, e or a supported "
                    "function."
                )


def _evaluate_node(node: ast.AST, x: Decimal) -> Decimal:
    if isinstance(node, ast.Constant):
        value = node.value
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise ExpressionError(
                "Only numeric constants are supported."
            )
        if isinstance(value, float) and not math.isfinite(value):
            raise ExpressionError("Constants must be finite.")
        return Decimal(str(value))

    if isinstance(node, ast.Name):
        if node.id == "x":
            return x
        if node.id in SUPPORTED_CONSTANTS:
            return SUPPORTED_CONSTANTS[node.id]
        raise ExpressionError(
            f"Unknown name '{node.id}'. Use x, pi, e or a supported function."
        )

    if isinstance(node, ast.UnaryOp):
        operand = _evaluate_node(node.operand, x)
        if isinstance(node.op, ast.USub):
            return -operand
        if isinstance(node.op, ast.UAdd):
            return operand
        raise ExpressionError("Unsupported unary operator.")

    if isinstance(node, ast.BinOp):
        left = _evaluate_node(node.left, x)
        right = _evaluate_node(node.right, x)
        if isinstance(node.op, ast.Add):
            return left + right
        if isinstance(node.op, ast.Sub):
            return left - right
        if isinstance(node.op, ast.Mult):
            return left * right
        if isinstance(node.op, ast.Div):
            if right == 0:
                raise ExpressionError("Division by zero is not allowed.")
            return left / right
        if isinstance(node.op, ast.Pow):
            if abs(right) > MAX_EXPONENT:
                raise ExpressionError(
                    f"Exponents must be between -{MAX_EXPONENT} and "
                    f"{MAX_EXPONENT}."
                )
            if left == 0 and right < 0:
                raise ExpressionError("Division by zero is not allowed.")
            return left**right
        raise ExpressionError("Unsupported operator.")

    if isinstance(node, ast.Call):
        if not isinstance(node.func, ast.Name):
            raise ExpressionError("Only named functions are supported.")
        name = node.func.id
        if name not in SUPPORTED_FUNCTIONS:
            raise ExpressionError(
                f"Unsupported function '{name}'. Supported functions: "
                + ", ".join(SUPPORTED_FUNCTIONS)
                + "."
            )
        if len(node.args) != 1 or node.keywords:
            raise ExpressionError(
                f"{name}() takes exactly one argument."
            )
        argument = _evaluate_node(node.args[0], x)
        return _apply_function(name, argument)

    raise ExpressionError("Unsupported syntax.")


def _apply_function(name: str, value: Decimal) -> Decimal:
    if name == "sqrt":
        if value < 0:
            raise ExpressionError("sqrt() requires a non-negative argument.")
        return value.sqrt()
    if name == "abs":
        return abs(value)
    if name == "floor":
        return Decimal(math.floor(value))
    if name == "ceil":
        return Decimal(math.ceil(value))

    # Transcendental functions: math has no Decimal equivalent. This is
    # the documented precision compromise of the allowlist.
    number = float(value)
    if name == "log" and number <= 0:
        raise ExpressionError("log() requires a positive argument.")
    if name == "log10" and number <= 0:
        raise ExpressionError("log10() requires a positive argument.")
    if name in ("asin", "acos") and not -1 <= number <= 1:
        raise ExpressionError(
            f"{name}() requires an argument between -1 and 1."
        )
    function = getattr(math, name)
    try:
        result = function(number)
    except (ValueError, OverflowError) as exc:
        raise ExpressionError(
            f"{name}() is undefined for this argument."
        ) from exc
    if not math.isfinite(result):
        raise ExpressionError(
            f"{name}() does not return a finite value here."
        )
    return Decimal(str(result))
