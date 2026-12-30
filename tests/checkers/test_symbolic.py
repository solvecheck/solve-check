import pytest

from solvecheck import Claim, IndependenceClass, Outcome, Problem, SymbolicEquivalence

checker = SymbolicEquivalence()


def run(reference: str | None, answer: str) -> Outcome:
    problem = Problem(statement="test", reference=reference)
    return checker.check(problem, Claim(answer=answer)).outcome


# (reference, claimed answer)
SHOULD_PASS = {
    "identical": ("x + 1", "x + 1"),
    "factored vs expanded": ("x^2 + 2*x + 1", "(x + 1)^2"),
    "reordered terms": ("x + 2", "2 + x"),
    "rationalized vs unrationalized": ("sqrt(2)/2", "1/sqrt(2)"),
    "fraction vs exact decimal": ("1/2", "0.5"),
    "common denominator": ("(2*x + 1)/(x*(x + 1))", "1/x + 1/(x + 1)"),
    "pythagorean identity": ("1", "sin(x)^2 + cos(x)^2"),
    "exponent rules": ("x^5", "x^2 * x^3"),
    "log of a power of e": ("3", "ln(e^3)"),
}

SHOULD_FAIL = {
    "sign error": ("x - 1", "x + 1"),
    "off by a constant": ("x^2", "x^2 + 1"),
    "off by a factor": ("x", "2*x"),
    "wrong coefficient after expanding": ("x^2 + 2*x + 1", "x^2 + x + 1"),
    "rounded decimal is not the exact value": ("1/3", "0.33"),
    "wrong constant": ("sqrt(2)", "1.414"),
    "dropped term in a rational expression": ("1/x + 1/(x + 1)", "1/x"),
}

SHOULD_BE_INCONCLUSIVE = {
    "equal only on part of the domain": ("x", "sqrt(x^2)"),
    "non-rational difference that does not simplify": ("sin(x)", "x"),
    "unparseable claim": ("x + 1", "the answer is x + 1"),
    "implicit multiplication in claim": ("2*x", "2x"),
    "unparseable reference": ("x +", "x"),
    "undeclared variable in claim": ("x", "y"),
    "missing reference": (None, "x"),
    "malicious claim": ("x", "__import__('os').system('true')"),
}


@pytest.mark.parametrize("case", SHOULD_PASS, ids=list(SHOULD_PASS))
def test_passes(case: str) -> None:
    assert run(*SHOULD_PASS[case]) is Outcome.PASS


@pytest.mark.parametrize("case", SHOULD_FAIL, ids=list(SHOULD_FAIL))
def test_fails(case: str) -> None:
    assert run(*SHOULD_FAIL[case]) is Outcome.FAIL


@pytest.mark.parametrize("case", SHOULD_BE_INCONCLUSIVE, ids=list(SHOULD_BE_INCONCLUSIVE))
def test_is_inconclusive(case: str) -> None:
    assert run(*SHOULD_BE_INCONCLUSIVE[case]) is Outcome.INCONCLUSIVE


def test_verdict_carries_identity_and_evidence() -> None:
    problem = Problem(statement="Expand", reference="x^2 + 2*x + 1")
    verdict = checker.check(problem, Claim(answer="(x + 1)^2"))
    assert verdict.checker == "symbolic-equivalence"
    assert verdict.independence is IndependenceClass.SYMBOLIC
    assert verdict.evidence["difference"] == "0"
    assert set(verdict.evidence) == {"claimed", "reference", "difference"}


def test_failure_evidence_shows_the_difference() -> None:
    problem = Problem(statement="Simplify", reference="x^2")
    verdict = checker.check(problem, Claim(answer="x^2 + 1"))
    assert verdict.outcome is Outcome.FAIL
    assert verdict.evidence["difference"] == "1"


def test_removable_singularity_is_a_documented_pass() -> None:
    # Known limit, recorded so a future domain-aware change is deliberate.
    assert run("x + 1", "(x^2 - 1)/(x - 1)") is Outcome.PASS


def test_multiple_variables() -> None:
    problem = Problem(statement="Expand", variables=("x", "y"), reference="x^2 - y^2")
    assert checker.check(problem, Claim(answer="(x - y)*(x + y)")).outcome is Outcome.PASS
    assert checker.check(problem, Claim(answer="(x - y)^2")).outcome is Outcome.FAIL
