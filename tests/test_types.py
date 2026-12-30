import json

import pytest

from solvecheck import (
    Checker,
    Claim,
    IndependenceClass,
    Outcome,
    Problem,
    ProblemKind,
    SymbolicEquivalence,
    Verdict,
)


def test_problem_round_trips_through_json() -> None:
    problem = Problem(
        statement="Expand (x + 1)^2",
        kind=ProblemKind.EXPRESSION,
        variables=("x",),
        reference="x^2 + 2*x + 1",
    )
    assert Problem.from_dict(json.loads(json.dumps(problem.to_dict()))) == problem


def test_problem_defaults_apply_when_fields_are_missing() -> None:
    problem = Problem.from_dict({"statement": "Simplify 2*x + x"})
    assert problem.kind is ProblemKind.EXPRESSION
    assert problem.variables == ("x",)
    assert problem.reference is None


def test_claim_round_trips_through_json() -> None:
    claim = Claim(answer="3*x", steps=("2*x + x", "3*x"))
    assert Claim.from_dict(json.loads(json.dumps(claim.to_dict()))) == claim


def test_verdict_round_trips_through_json() -> None:
    verdict = Verdict(
        outcome=Outcome.FAIL,
        checker="symbolic-equivalence",
        independence=IndependenceClass.SYMBOLIC,
        reason="differs by a nonzero constant",
        evidence={"difference": "1"},
    )
    assert Verdict.from_dict(json.loads(json.dumps(verdict.to_dict()))) == verdict


def test_verdict_evidence_cannot_be_changed_after_creation() -> None:
    source = {"difference": "0"}
    verdict = Verdict(Outcome.PASS, "c", IndependenceClass.SYMBOLIC, "ok", source)
    source["difference"] = "tampered"
    assert verdict.evidence["difference"] == "0"
    with pytest.raises(TypeError):
        verdict.evidence["difference"] = "tampered"  # type: ignore[index]


def test_dataclasses_are_frozen() -> None:
    claim = Claim(answer="x")
    with pytest.raises(AttributeError):
        claim.answer = "y"  # type: ignore[misc]


def test_unknown_outcome_is_rejected() -> None:
    with pytest.raises(ValueError):
        Verdict.from_dict(
            {"outcome": "maybe", "checker": "c", "independence": "symbolic", "reason": "r"}
        )


def test_symbolic_checker_satisfies_the_protocol() -> None:
    assert isinstance(SymbolicEquivalence(), Checker)
