import pytest
import sympy as sp

from solvecheck.parsing import ParseError, parse_expression

x = sp.Symbol("x", real=True)
y = sp.Symbol("y", real=True)

ACCEPTED = {
    "integer": ("42", sp.Integer(42)),
    "decimal is read exactly": ("0.1", sp.Rational(1, 10)),
    "fraction": ("1/2", sp.Rational(1, 2)),
    "negative": ("-x", -x),
    "caret power": ("x^2", x**2),
    "double-star power": ("x**2", x**2),
    "power is right associative": ("2^3^2", sp.Integer(512)),
    "caret binds tighter than addition": ("x^2 + 1", x**2 + 1),
    "caret binds tighter than multiplication": ("2*x^3", 2 * x**3),
    "caret binds tighter than unary minus": ("-x^2", -(x**2)),
    "precedence": ("1 + 2*x", 1 + 2 * x),
    "parentheses": ("(x + 1)*(x - 1)", (x + 1) * (x - 1)),
    "square root": ("sqrt(2)/2", sp.sqrt(2) / 2),
    "constant pi": ("2*pi", 2 * sp.pi),
    "constant e": ("e^x", sp.exp(x)),
    "natural log": ("ln(x)", sp.log(x)),
    "trig": ("sin(x)^2 + cos(x)^2", sp.sin(x) ** 2 + sp.cos(x) ** 2),
    "absolute value": ("abs(x)", sp.Abs(x)),
    "surrounding whitespace": ("   x + 1  ", x + 1),
}


@pytest.mark.parametrize("case", ACCEPTED, ids=list(ACCEPTED))
def test_accepts(case: str) -> None:
    text, expected = ACCEPTED[case]
    assert parse_expression(text) == expected


def test_declared_variables_are_available() -> None:
    assert parse_expression("x + y", variables=("x", "y")) == x + y


REJECTED = {
    "empty": "",
    "whitespace only": "   ",
    "undeclared variable": "y + 1",
    "implicit multiplication": "2x",
    "import": "__import__('os').system('true')",
    "attribute access": "x.__class__",
    "unknown function": "eval(x)",
    "function as a value": "sqrt",
    "string literal": "'x'",
    "boolean": "True",
    "complex literal": "2j",
    "comparison": "x > 1",
    "list": "[x]",
    "lambda": "lambda: 1",
    "subscript": "x[0]",
    "keyword argument": "sqrt(x=4)",
    "two arguments": "log(8, 2)",
    "statement": "x = 1",
    "division by zero": "1/0",
    "zero to a negative power": "0^(-1)",
    "huge exponent": "9^99999",
    "floor division": "x // 2",
    "unbalanced parenthesis": "(x + 1",
}


@pytest.mark.parametrize("case", REJECTED, ids=list(REJECTED))
def test_rejects(case: str) -> None:
    with pytest.raises(ParseError):
        parse_expression(REJECTED[case])


def test_rejects_overlong_input() -> None:
    with pytest.raises(ParseError):
        parse_expression("1+" * 2_000 + "1")


def test_rejects_deep_nesting() -> None:
    with pytest.raises(ParseError):
        parse_expression("-" * 500 + "x")


def test_rejects_a_variable_named_like_a_function() -> None:
    with pytest.raises(ParseError):
        parse_expression("sqrt + 1", variables=("sqrt",))


def test_rejected_input_is_never_executed(tmp_path: pytest.TempPathFactory) -> None:
    marker = tmp_path / "executed"  # type: ignore[operator]
    with pytest.raises(ParseError):
        parse_expression(f"open({str(marker)!r}, 'w')")
    assert not marker.exists()
