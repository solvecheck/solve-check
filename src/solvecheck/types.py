"""Core data types shared by every checker.

Everything here is immutable and serializes to plain JSON types, so verdicts
can be stored, diffed, and replayed.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from enum import StrEnum
from types import MappingProxyType
from typing import Any, Protocol, runtime_checkable


class Outcome(StrEnum):
    """What a checker concluded."""

    PASS = "pass"  # noqa: S105 - an outcome label, not a credential
    FAIL = "fail"
    INCONCLUSIVE = "inconclusive"


class IndependenceClass(StrEnum):
    """How a checker reaches its conclusion.

    Two checkers in the same class can fail for the same reason, so agreement
    between them is weaker evidence than agreement across classes.
    """

    SYMBOLIC = "symbolic"
    NUMERIC = "numeric"
    MODEL = "model"


class ProblemKind(StrEnum):
    EXPRESSION = "expression"
    EQUATION = "equation"
    INEQUALITY = "inequality"
    SYSTEM = "system"


@dataclass(frozen=True, slots=True)
class Problem:
    """A math problem and, when known, its reference answer."""

    statement: str
    kind: ProblemKind = ProblemKind.EXPRESSION
    variables: tuple[str, ...] = ("x",)
    reference: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "statement": self.statement,
            "kind": self.kind.value,
            "variables": list(self.variables),
            "reference": self.reference,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> Problem:
        return cls(
            statement=str(data["statement"]),
            kind=ProblemKind(data.get("kind", ProblemKind.EXPRESSION.value)),
            variables=tuple(str(v) for v in data.get("variables", ("x",))),
            reference=None if data.get("reference") is None else str(data["reference"]),
        )


@dataclass(frozen=True, slots=True)
class Claim:
    """The answer being checked, plus any worked steps that led to it."""

    answer: str
    steps: tuple[str, ...] = ()

    def to_dict(self) -> dict[str, Any]:
        return {"answer": self.answer, "steps": list(self.steps)}

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> Claim:
        return cls(
            answer=str(data["answer"]),
            steps=tuple(str(s) for s in data.get("steps", ())),
        )


@dataclass(frozen=True, slots=True)
class Verdict:
    """One checker's conclusion, with the evidence behind it."""

    outcome: Outcome
    checker: str
    independence: IndependenceClass
    reason: str
    evidence: Mapping[str, str] = field(default_factory=dict)

    def __post_init__(self) -> None:
        # Freeze the evidence so a verdict can't be altered after the fact.
        object.__setattr__(self, "evidence", MappingProxyType(dict(self.evidence)))

    def to_dict(self) -> dict[str, Any]:
        return {
            "outcome": self.outcome.value,
            "checker": self.checker,
            "independence": self.independence.value,
            "reason": self.reason,
            "evidence": dict(self.evidence),
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> Verdict:
        return cls(
            outcome=Outcome(data["outcome"]),
            checker=str(data["checker"]),
            independence=IndependenceClass(data["independence"]),
            reason=str(data["reason"]),
            evidence={str(k): str(v) for k, v in data.get("evidence", {}).items()},
        )


@runtime_checkable
class Checker(Protocol):
    """One verification method.

    A checker never guesses. When it cannot decide, it returns an
    ``INCONCLUSIVE`` verdict with a reason, and it does not raise on bad input.
    """

    @property
    def id(self) -> str: ...

    @property
    def independence(self) -> IndependenceClass: ...

    def check(self, problem: Problem, claim: Claim) -> Verdict: ...
