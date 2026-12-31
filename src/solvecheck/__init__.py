"""Solvecheck: verify AI-generated math answers with independent, deterministic checks."""

from solvecheck.checkers import SymbolicEquivalence
from solvecheck.timeout import DEFAULT_TIMEOUT_SECONDS, WithTimeout
from solvecheck.types import (
    Checker,
    Claim,
    IndependenceClass,
    Outcome,
    Problem,
    ProblemKind,
    Verdict,
)

__version__ = "0.0.1"

__all__ = [
    "DEFAULT_TIMEOUT_SECONDS",
    "Checker",
    "Claim",
    "IndependenceClass",
    "Outcome",
    "Problem",
    "ProblemKind",
    "SymbolicEquivalence",
    "Verdict",
    "WithTimeout",
    "__version__",
]
