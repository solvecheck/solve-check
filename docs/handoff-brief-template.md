# Session handoff brief

One brief per terminal session. One session per backlog issue.

## Template

```
# Brief: <issue number and title>

## Why
<One or two sentences. What this unlocks and why now.>

## Scope
- <Concrete thing to build>
- <Concrete thing to build>

## Done criteria
- [ ] <Observable, testable outcome>
- [ ] <Observable, testable outcome>
- [ ] Tests, lint, and type check pass

## Out of scope
- <Tempting adjacent work to leave alone>

## Key files
- <path>: <what it is or will be>

## Guardrails
- <Rule from AGENTS.md that matters most for this task>
```

## Filled example: issue 3

```
# Brief: #3 Symbolic equivalence checker for single-variable expressions

## Why
This is the first real checker and the one every later checker is compared against. Nothing else in Milestone 0 is useful until it exists.

## Scope
- Add `checkers/symbolic.py` with a `SymbolicEquivalence` checker implementing the `Checker` protocol
- Compare a claimed expression to the reference expression for a single real variable
- Return `pass`, `fail`, or `inconclusive`, with the simplified difference as evidence
- Declare the independence class as `symbolic`

## Done criteria
- [ ] Passes on: factored vs expanded, reordered terms, rationalized vs unrationalized denominators
- [ ] Fails on: sign error, off by a constant, off by a factor
- [ ] Returns `inconclusive` (not an exception) when the difference can't be reduced to zero or shown nonzero
- [ ] Table-driven tests with a named case for each line above
- [ ] Tests, lint, and type check pass

## Out of scope
- Parsing LaTeX or prose (issue 10 and 11). Plain-text input goes through the whitelist parser only.
- Multi-variable expressions
- Timeouts (issue 4)
- Numeric fallback (issue 8)

## Key files
- src/solvecheck/types.py: existing protocol and dataclasses, read-only for this task
- src/solvecheck/checkers/symbolic.py: new
- tests/checkers/test_symbolic.py: new

## Guardrails
- Never guess: an undecided comparison is `inconclusive`
- Don't change `types.py`. If the protocol doesn't fit, stop and flag it.
```

## Tips for sessions where the assistant offers several responses

- Decide your acceptance criteria before reading any response. The done criteria above are the rubric.
- Run the tests on each candidate before comparing style.
- Prefer the response that stays in scope over the one that does more.
