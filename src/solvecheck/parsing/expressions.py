"""Whitelist parser for plain-text math expressions.

Model output is untrusted text. SymPy's ``sympify`` and ``parse_expr`` evaluate
their input as Python, so they are never called on it. This parser reads the
text into a syntax tree and builds a SymPy expression node by node, accepting
only numbers, declared variables, a few constants, arithmetic, and a short list
of functions. Anything else is a ``ParseError``.
"""

from __future__ import annotations

import ast
from collections.abc import Callable, Sequence
from typing import Any

import sympy as sp

MAX_INPUT_LENGTH = 2_000
MAX_INTEGER_EXPONENT = 1_000
MAX_DEPTH = 100

_CONSTANTS: dict[str, Any] = {"pi": sp.pi, "e": sp.E}

_FUNCTIONS: dict[str, Callable[[Any], Any]] = {
    "sqrt": sp.sqrt,
    "abs": sp.Abs,
    "exp": sp.exp,
    "ln": sp.log,
    "log": sp.log,
    "sin": sp.sin,
    "cos": sp.cos,
    "tan": sp.tan,
}


class ParseError(ValueError):
    """The text is not an expression this parser accepts."""


def parse_expression(text: str, variables: Sequence[str] = ("x",)) -> sp.Expr:
    """Parse ``text`` into a SymPy expression over real ``variables``.

    Accepts ``+ - * /``, powers written ``**`` or ``^``, parentheses, integer
    and decimal literals (decimals are read exactly, so ``0.5`` is one half),
    the constants ``pi`` and ``e``, and the functions in ``_FUNCTIONS``.
    """
    stripped = text.strip()
    if not stripped:
        raise ParseError("empty expression")
    if len(stripped) > MAX_INPUT_LENGTH:
        raise ParseError(f"expression longer than {MAX_INPUT_LENGTH} characters")

    reserved = set(_CONSTANTS) | set(_FUNCTIONS)
    clash = sorted(reserved.intersection(variables))
    if clash:
        raise ParseError(f"variable name is reserved: {clash[0]}")
    symbols = {name: sp.Symbol(name, real=True) for name in variables}

    # Python reads ^ as XOR, which binds looser than + and *. Rewrite it to **
    # before parsing so "x^2 + 1" keeps the precedence a math reader expects.
    source = stripped.replace("^", "**")

    try:
        tree = ast.parse(source, mode="eval")
    except (SyntaxError, ValueError, RecursionError, MemoryError) as exc:
        raise ParseError(f"not a valid expression: {stripped!r}") from exc

    return _convert(tree.body, source, symbols, depth=0)


def _convert(node: ast.expr, source: str, symbols: dict[str, sp.Symbol], depth: int) -> Any:
    if depth > MAX_DEPTH:
        raise ParseError("expression is nested too deeply")
    nxt = depth + 1

    if isinstance(node, ast.Constant):
        return _number(node, source)

    if isinstance(node, ast.Name):
        if node.id in symbols:
            return symbols[node.id]
        if node.id in _CONSTANTS:
            return _CONSTANTS[node.id]
        raise ParseError(f"unknown name: {node.id}")

    if isinstance(node, ast.UnaryOp):
        operand = _convert(node.operand, source, symbols, nxt)
        if isinstance(node.op, ast.USub):
            return -operand
        if isinstance(node.op, ast.UAdd):
            return operand
        raise ParseError("unsupported unary operator")

    if isinstance(node, ast.BinOp):
        left = _convert(node.left, source, symbols, nxt)
        right = _convert(node.right, source, symbols, nxt)
        if isinstance(node.op, ast.Add):
            return left + right
        if isinstance(node.op, ast.Sub):
            return left - right
        if isinstance(node.op, ast.Mult):
            return left * right
        if isinstance(node.op, ast.Div):
            if right == 0:
                raise ParseError("division by zero")
            return left / right
        if isinstance(node.op, ast.Pow):
            return _power(left, right)
        raise ParseError("unsupported operator")

    if isinstance(node, ast.Call):
        if not isinstance(node.func, ast.Name) or node.func.id not in _FUNCTIONS:
            raise ParseError("unsupported function")
        if node.keywords or len(node.args) != 1:
            raise ParseError(f"{node.func.id} takes exactly one argument")
        return _FUNCTIONS[node.func.id](_convert(node.args[0], source, symbols, nxt))

    raise ParseError(f"unsupported syntax: {type(node).__name__}")


def _number(node: ast.Constant, source: str) -> Any:
    value = node.value
    if isinstance(value, bool) or not isinstance(value, int | float):
        raise ParseError("only integer and decimal numbers are allowed")
    if isinstance(value, int):
        return sp.Integer(value)
    # Read the literal as written so 0.1 is exactly one tenth, not a float.
    literal = ast.get_source_segment(source, node)
    if literal is None:
        raise ParseError("could not read a numeric literal")
    try:
        return sp.Rational(literal.replace("_", ""))
    except (TypeError, ValueError) as exc:
        raise ParseError(f"not a number: {literal!r}") from exc


def _power(base: Any, exponent: Any) -> Any:
    if exponent.is_Integer and abs(int(exponent)) > MAX_INTEGER_EXPONENT:
        raise ParseError(f"exponent larger than {MAX_INTEGER_EXPONENT}")
    if base == 0 and exponent.is_negative:
        raise ParseError("division by zero")
    return base**exponent
