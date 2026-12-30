# AGENTS.md

Instructions for any AI coding assistant working in this repository. Goes in the repo root.

## What this project is

Solvecheck is a Python library and CLI that verifies AI-generated math answers with independent, deterministic checks. See `docs/project-brief.md` for the design and `docs/backlog.md` for scope.

## Commands

```bash
uv sync                      # install dependencies
uv run pytest                # run tests
uv run pytest -x -q path     # run one file, stop on first failure
uv run ruff check .          # lint
uv run ruff format .         # format
uv run mypy                  # type check
uv run solvecheck bench      # run the benchmark
```

Run tests, lint, and type check before calling any task done.

## Layout

```
src/solvecheck/
  types.py          Problem, Claim, Verdict, Checker protocol
  checkers/         one module per checker
  parsing/          input normalization and answer extraction
  panel.py          combining verdicts under a policy
  bench/            benchmark loader, runner, report
  cli.py            command-line entry point
tests/              mirrors src/ layout
benchmarks/         labeled cases, versioned data files
docs/               brief, backlog, architecture, guides
```

## Rules that don't bend

1. **Deterministic checks decide.** No code path may return `pass` on a model's opinion alone.
2. **Never guess.** If a checker can't decide, it returns `inconclusive` with a reason. It doesn't raise and it doesn't default to pass or fail.
3. **Every check has a timeout.** Symbolic work can hang. Expiry returns `inconclusive`.
4. **Every checker declares its independence class.** The panel depends on it.
5. **No network in the core package.** Anything that calls out lives behind the optional `judge` extra.
6. **No secrets in the repo.** Keys come from environment variables.
7. **Never evaluate untrusted text.** No `eval`, `exec`, `sympify`, or `parse_expr` on input. All parsing goes through `solvecheck.parsing`, which builds expressions from a whitelist.
8. **Clean room.** Don't import, copy, or adapt code or data from outside this repo beyond its declared dependencies. If asked to, stop and say so.

## Conventions

- Python 3.12. Full type hints. `mypy` passes in strict mode on `src/`.
- Frozen dataclasses for data. No hidden mutable state.
- A new checker ships with unit tests, at least one benchmark case per error category it claims to handle, and a line in the docs.
- Tests are table-driven where the cases are similar. Name the case, don't number it.
- Seed anything random. A failing test must reproduce.
- Small, focused commits with imperative messages: "Add substitution checker", not "updates".
- Don't add a dependency without saying why in the commit message.

## Scope discipline

- Work one backlog issue at a time. If the task needs something outside its stated scope, stop and flag it instead of expanding.
- Don't refactor code the task doesn't touch.
- Don't add configuration options nobody has asked for.

## When judging between approaches

Prefer, in order: correctness, a clear `inconclusive` over a clever guess, fewer moving parts, speed.
