# Solvecheck: project brief

Name decided Dec 30, 2026, after a search and package-name check. "Crosscheck" was dropped: crowded search results and already taken on PyPI.

Ownership decided Dec 30, 2026: Elizabeth Simonian Keleshian owns Solvecheck personally and holds the copyright. The Apache-2.0 license lets anyone use it, including Kairo, as long as they keep the license and copyright notices.

## What it is

An open-source Python library and CLI that verifies AI-generated math answers using independent, deterministic checks. Given a problem and a model's answer, it returns a verdict (pass, fail, or inconclusive) with the evidence behind it.

On top of the library sits a public leaderboard: the same benchmark run across the major AI models, answering "which AI is best at math?" with reproducible numbers.

## Why it exists

- LLMs get math wrong at a nonzero rate, and asking a second model whether the first was right inherits the same failure modes.
- A check is only worth as much as its independence from the thing it checks. Symbolic and numeric methods fail for different reasons than a language model does.
- Most teams building tutoring or grading tools reimplement this badly. A small, well-tested library with a published benchmark is useful to them and credible as a reference.

## What it's for, practically

1. The repo for the Alignerr "Software Engineer - Project Creation" role: a project I own, with a deep backlog and ground-truth tests.
2. A public artifact that shows what "more than prompting" looks like.
3. A portfolio piece for MS CS applications.
4. A leaderboard site that earns links and search traffic from people asking which AI is best at math.

## Prior art to read before week 1

- **VeriMath** (PyPI `verimath`, v0.3.0 released Dec 18, 2026, Apache-2.0): exact math answer verification with three-state verdicts and grading of worked responses. Closest existing project. Read the repo, then decide whether to differentiate or build on it.
- **MathCheck** (Tampere University): step-by-step checking of student solutions. Academic, not aimed at AI output.

Where Solvecheck aims to be different: a panel that requires agreement across independence classes, step validation with the failing step named, and a published, reproducible benchmark of AI models.

## Where the search demand is

Almost nobody searches for the tool category ("llm math benchmark", "math verifier": about 20 searches a month each). The demand is in the question the leaderboard answers. Semrush, US, monthly searches and difficulty out of 100, Dec 2026:

| Keyword | Searches | Difficulty |
|---|---|---|
| best ai for math | 2,900 | 49 |
| which ai is best at math | 320 | 24 |
| is chatgpt good at math | 210 | 35 |
| can chatgpt do math | 170 | 30 |
| llm benchmark | 2,400 | 57 |
| llm as a judge | 1,900 | 54 |
| ai grading | 1,600 | 36 |
| llm evaluation | 1,300 | 40 |

## Design principles

- **Deterministic checks decide.** A model judge can add a second opinion. It can never be the only basis for a pass.
- **Independence is tracked, not assumed.** Every checker declares its independence class (symbolic, numeric, model). The panel policy requires agreement across classes, not just a count.
- **Inconclusive is a first-class result.** A checker that can't decide says so. It never guesses.
- **Everything is measured.** A checker isn't done until the benchmark reports its false-accept and false-reject rates.
- **Earn every dependency.** No service, abstraction, or package until a backlog item needs it.

## Core concepts

| Concept | Role |
|---|---|
| `Problem` | The statement, its type (equation, expression, inequality, system), the variable(s), and an optional reference answer |
| `Claim` | The answer being checked, plus optional worked steps |
| `Checker` | One verification method. Takes a problem and a claim, returns a verdict |
| `Verdict` | `pass`, `fail`, or `inconclusive`, with evidence, the checker's id, and its independence class |
| `Panel` | Runs several checkers and combines their verdicts under a stated policy |
| `Benchmark` | Labeled cases (correct answers and plausible wrong ones) used to score checkers and panels |

## Checkers, in build order

1. **Symbolic equivalence.** Is the claimed expression equivalent to the reference, under stated assumptions?
2. **Substitution.** Does the claimed solution satisfy the original equation?
3. **Numeric sampling.** Do the two expressions agree at random points in the domain? Used when symbolic simplification is inconclusive.
4. **Solution-set comparison.** Same roots, nothing missing, nothing extraneous.
5. **Step validation.** Does each worked step preserve the solution set of the one before it?
6. **Form requirements.** Kept separate from equivalence: "simplified", "factored", "exact, not decimal".
7. **Model judge (optional extra).** Provider-pluggable second opinion. Advisory only.

## Stack

- Python 3.12, SymPy for the symbolic work
- `uv` for environments and packaging
- `pytest` and `hypothesis` for tests, `ruff` for lint and format, `mypy` for types
- GitHub Actions for CI
- No network calls in the core package. The model judge lives behind an optional extra.

## Known hard parts

- **Parsing.** Answers arrive as LaTeX, plain text, or prose with an answer buried in it. Normalization is its own workstream.
- **Untrusted input.** Model output is untrusted text. Nothing in Solvecheck may `eval` it, and SymPy's own string parser does exactly that. Parsing goes through a whitelist parser that builds expressions node by node.
- **Hangs.** Symbolic simplification can run forever on adversarial input. Every check needs a timeout and a clean `inconclusive` on expiry.
- **Domains and assumptions.** `sqrt(x^2)` and `x` are equal only for some `x`. Assumptions have to be explicit.
- **Tolerance.** When a decimal counts as equal to an exact value is a policy decision, not a default.

## Out of scope for now

- Word-problem understanding (turning prose into math). Solvecheck checks answers; it doesn't read problems.
- Proof checking.
- Any tutoring behavior: hints, pedagogy, student modeling.
- A hosted service or web UI.

## Guardrails

- **Clean room.** Written fresh. No code, prompts, problem data, or student data from Kairo, AbaKAiro, Rearc, or any client. Ideas and general principles are fine; artifacts are not.
- **Problem sources.** Benchmark cases are self-authored or from openly licensed sources, with the license recorded per case.
- **No secrets in the repo.** Model-judge keys come from the environment.

## Open decisions

| Decision | Default I'm running with | Revisit when |
|---|---|---|
| Where the repo lives | The `solvecheck` GitHub organization (decided) | Only if ownership changes |
| License | Apache-2.0 | Before first push |
| Name | Solvecheck (decided) | Only if a trademark or domain check fails |
| Public from day one, or private until v0.1 | Public | Before first push |
| Where the leaderboard site lives | Under AbaKairo's domain, with the standalone domain registered and redirected | Before Milestone 3 |
| Who pays for leaderboard runs | Not decided. Runs across several models use API credits | Before Milestone 3 |
