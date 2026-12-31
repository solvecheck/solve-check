# Solvecheck

Verify AI-generated math answers with independent, deterministic checks.

Language models get math wrong some of the time, and asking a second model whether the first was right inherits the same failure modes. Solvecheck checks an answer with methods that fail for different reasons than a model does, and it tells you when it can't decide instead of guessing.

**Status:** pre-alpha. One checker so far. The API will change.

## Example

```python
from solvecheck import Claim, Problem, SymbolicEquivalence

problem = Problem(statement="Expand (x + 1)^2", reference="x^2 + 2*x + 1")
checker = SymbolicEquivalence()

checker.check(problem, Claim(answer="(x + 1)^2")).outcome  # pass
checker.check(problem, Claim(answer="x^2 + x + 1")).outcome  # fail
checker.check(problem, Claim(answer="the answer is 4")).outcome  # inconclusive
```

Every verdict carries its evidence:

```python
verdict = checker.check(problem, Claim(answer="x^2 + x + 1"))
verdict.reason  # "difference is a nonzero rational function"
verdict.evidence  # {"claimed": ..., "reference": ..., "difference": "-x"}
```

## Three outcomes, on purpose

| Outcome | Meaning |
|---|---|
| `pass` | The check proved the answer matches |
| `fail` | The check proved it doesn't |
| `inconclusive` | The check couldn't decide, and says why |

A simplifier that fails to reduce a difference to zero has not shown two expressions differ. Solvecheck reports that as `inconclusive`, never as `fail`.

## Time limits

Symbolic work can run for a very long time on awkward input. Wrap any checker in `WithTimeout`, and a check that overruns its limit comes back as `inconclusive` instead of hanging:

```python
from solvecheck import Claim, Problem, SymbolicEquivalence, WithTimeout

checker = WithTimeout(SymbolicEquivalence(), seconds=2)
problem = Problem(statement="Expand", reference="(x + 1)^1000 * (x + 2)^1000")

verdict = checker.check(problem, Claim(answer="(x^2 + 3*x + 2)^1000 + 1"))
verdict.outcome  # inconclusive
verdict.reason  # "timed out at the 2 second limit"
```

The default limit is 5 seconds. On the main thread of a Linux or macOS process the check is interrupted and stops. Anywhere else (a worker thread, Windows) the wrapper stops waiting at the limit and the abandoned check runs on in a background thread until it finishes or the process exits.

## Input is never evaluated

Model output is untrusted text. Solvecheck parses it with a whitelist parser that builds expressions node by node. It never calls `eval`, and it never hands input to a parser that does.

## Development

```bash
uv sync
uv run pytest
uv run ruff check .
uv run mypy
```

See `docs/project-brief.md` for the design and `docs/backlog.md` for what's next.

## License

Copyright 2026 Elizabeth Simonian Keleshian

Licensed under the Apache License, Version 2.0. See `LICENSE`.
