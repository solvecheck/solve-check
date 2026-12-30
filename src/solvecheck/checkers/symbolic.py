"""Symbolic equivalence: is the claimed expression the same as the reference?

The checker decides only what it can prove.

* ``PASS`` when the difference simplifies to exactly zero.
* ``FAIL`` when the difference is a nonzero constant, or a rational function
  that is not identically zero. Rational functions have a canonical form, so a
  nonzero result there is a proof, not a failed simplification.
* ``INCONCLUSIVE`` for everything else. A simplifier that fails to reach zero
  has not shown two expressions differ.

Known limit: equivalence ignores removable singularities, so ``(x**2 - 1)/(x - 1)``
and ``x + 1`` pass even though they differ at ``x = 1``. Domain handling is a
separate backlog item.
"""

from __future__ import annotations

from typing import Any

import sympy as sp

from solvecheck.parsing import ParseError, parse_expression
from solvecheck.types import Claim, IndependenceClass, Outcome, Problem, Verdict


class SymbolicEquivalence:
    """Compare a claimed expression to the reference by symbolic simplification."""

    id = "symbolic-equivalence"
    independence = IndependenceClass.SYMBOLIC

    def check(self, problem: Problem, claim: Claim) -> Verdict:
        if problem.reference is None:
            return self._verdict(Outcome.INCONCLUSIVE, "problem has no reference answer")

        try:
            reference = parse_expression(problem.reference, problem.variables)
        except ParseError as exc:
            return self._verdict(Outcome.INCONCLUSIVE, f"could not parse reference: {exc}")
        try:
            claimed = parse_expression(claim.answer, problem.variables)
        except ParseError as exc:
            return self._verdict(Outcome.INCONCLUSIVE, f"could not parse claim: {exc}")

        return self.compare(claimed, reference)

    def compare(self, claimed: Any, reference: Any) -> Verdict:
        """Compare two already-parsed expressions."""
        evidence = {"claimed": str(claimed), "reference": str(reference)}
        try:
            difference = sp.simplify(claimed - reference)
        except Exception as exc:  # a checker reports, it does not raise
            return self._verdict(
                Outcome.INCONCLUSIVE,
                f"simplification failed: {type(exc).__name__}",
                evidence,
            )
        evidence["difference"] = str(difference)

        if difference == 0 or difference.is_zero is True:
            return self._verdict(Outcome.PASS, "difference simplifies to zero", evidence)

        if not difference.free_symbols:
            if difference.is_zero is False:
                return self._verdict(Outcome.FAIL, "differs by a nonzero constant", evidence)
            return self._verdict(
                Outcome.INCONCLUSIVE, "could not decide whether a constant is zero", evidence
            )

        if difference.is_rational_function():
            numerator, _ = sp.fraction(sp.cancel(difference))
            if sp.expand(numerator) == 0:
                return self._verdict(Outcome.PASS, "difference cancels to zero", evidence)
            return self._verdict(
                Outcome.FAIL, "difference is a nonzero rational function", evidence
            )

        return self._verdict(
            Outcome.INCONCLUSIVE,
            "difference did not simplify to zero and is not provably nonzero",
            evidence,
        )

    def _verdict(
        self, outcome: Outcome, reason: str, evidence: dict[str, str] | None = None
    ) -> Verdict:
        return Verdict(
            outcome=outcome,
            checker=self.id,
            independence=self.independence,
            reason=reason,
            evidence=evidence or {},
        )
