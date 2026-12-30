# Solvecheck backlog

Source of truth for scope. One issue is one terminal session: small enough to finish, with tests as the acceptance criteria.

Milestones 0 through 2 are the groundwork that makes the repo substantial. Milestone 3 is the leaderboard. Milestone 4 is the long tail, held back on purpose for paid Alignerr sessions.

## How the work gets done

- Milestones 0 through 3: Claude works one issue at a time in the background and opens a pull request. Nothing merges without my review.
- Milestone 4: reserved for Alignerr sessions. Don't automate these.

## Milestone 0: skeleton that runs (week 1)

| # | Issue | Done when |
|---|---|---|
| 1 | Scaffold the package: `uv` project, `src/solvecheck`, `ruff`, `mypy`, `pytest`, GitHub Actions CI | CI is green on an empty test suite; `uv run pytest` works from a fresh clone |
| 2 | Core types: `Problem`, `Claim`, `Verdict`, `Checker` protocol | Types are frozen dataclasses with full type hints; round-trip to and from JSON is tested |
| 3 | Symbolic equivalence checker for single-variable expressions, with a whitelist parser for plain-text input (no `eval`) | Passes on factored vs expanded, reordered terms, rationalized denominators; fails on sign errors and off-by-constant; parser rejects anything outside the whitelist |
| 4 | Timeout wrapper for all checks | A deliberately slow expression returns `inconclusive` with a timeout reason inside the configured limit |
| 5 | `solvecheck verify` CLI | Takes a problem and a claim from flags or a JSON file; prints a verdict; exit code reflects the result |
| 6 | README v0: what it is, install, one worked example | A new reader can run the example in under five minutes |

## Milestone 1: real coverage (week 2)

| # | Issue | Done when |
|---|---|---|
| 7 | Substitution checker for equations | Accepts true roots; rejects extraneous roots from squaring both sides |
| 8 | Numeric sampling checker | Agrees with symbolic on the existing cases; decides at least some cases symbolic leaves inconclusive; seeded and reproducible |
| 9 | Solution-set comparison | Detects a missing root, an extra root, and reordered roots as distinct outcomes |
| 10 | Input normalization: LaTeX and plain-text answers into expressions | A table-driven test of 50+ input strings parses to the expected expression or a clear parse error |
| 11 | Answer extraction from prose ("so x = 3 or x = -3") | Handles the common phrasings in a test table; returns `inconclusive` when no answer can be isolated |
| 12 | Benchmark format and loader | Cases live in versioned data files with a label, an error category, a source, and a license |
| 13 | Benchmark v0: 100 labeled cases across algebra | Each error category has at least 8 cases; every case validates against the schema |
| 14 | `solvecheck bench` command | Reports false-accept, false-reject, and inconclusive rates per checker |

## Milestone 2: the panel and the story (week 3)

| # | Issue | Done when |
|---|---|---|
| 15 | `Panel` with pluggable policies | Default policy requires agreement across two independence classes; a disagreement returns `inconclusive` with both verdicts attached |
| 16 | Independence classes on every checker | The panel refuses a policy that could pass on a single class; tested |
| 17 | Step validation for worked solutions | Flags the first step that changes the solution set, and names it |
| 18 | Form-requirement checks: simplified, factored, exact | Reported separately from equivalence, so "right value, wrong form" is its own outcome |
| 19 | Benchmark report: Markdown and JSON output | `bench` writes a report file; the README embeds the current numbers |
| 20 | Property-based tests with `hypothesis` | Generated equivalent pairs always pass; generated perturbed pairs never pass |
| 21 | Docs: architecture page and "writing a checker" guide | A contributor can add a checker by following the guide alone |
| 22 | Tag v0.1.0 | Changelog written; CI green; benchmark numbers in the README match the tagged commit |

## Milestone 3: the leaderboard

| # | Issue | Done when |
|---|---|---|
| 23 | Model runner: send benchmark problems to a model and capture its answer | Provider-neutral interface with one adapter; lives behind an optional extra; keys from the environment; raw responses saved |
| 24 | Scoring pipeline: run captured answers through the panel | One command turns a folder of raw responses into a scored results file; reruns are deterministic |
| 25 | Adapters for the other major providers | Each adapter passes the same contract tests against recorded responses |
| 26 | Published methodology page | States the problem set, prompts, scoring rules, and limits; anyone can rerun it from the repo |
| 27 | Static leaderboard site generated from results files | Site builds from the repo with one command; no hand-edited numbers anywhere |
| 28 | Per-model pages and a "how each model fails" breakdown by error category | Every number on a page traces to a row in a results file |
| 29 | SEO foundation for the site | Titles and descriptions target "best ai for math" and "which ai is best at math"; structured data validates; sitemap and canonical URLs in place |
| 30 | Refresh workflow for new model releases | Adding a model is one config entry and one command; the site shows the run date for every model |
| 31 | Launch post: why a second model can't grade the first | Explains independence of checkers with real examples from the benchmark |

## Milestone 4 and beyond: the long tail (reserved for Alignerr sessions)

Domain coverage
- Inequalities and interval answers
- Systems of linear equations
- Trigonometric identities and periodic solution sets
- Derivatives
- Antiderivatives (equal up to a constant)
- Limits
- Units and dimensional analysis
- Decimal tolerance policies, configurable per problem

Robustness
- Fuzzing the parser against malformed LaTeX
- Assumption handling (real vs complex, positive variables)
- Subprocess isolation for checks, so a crash can't take down a batch
- Performance: batch mode and caching of parsed expressions

Model judge (optional extra)
- Provider-neutral interface
- First provider adapter
- Benchmark the judge alone vs the deterministic panel, and publish the comparison

Developer experience
- Plugin entry points for third-party checkers
- PyPI release and versioning policy
- Benchmark v1: 500 cases, with contributed cases reviewed against the schema
- Contribution guide and issue templates

## Benchmark error categories

Should be accepted
- Factored vs expanded
- Reordered terms or reordered solutions
- Rationalized vs unrationalized
- Fraction vs equivalent exact form

Should be rejected
- Sign error
- Dropped solution
- Extraneous root
- Off by a constant or a factor
- Correct on a restricted domain only
- Arithmetic slip in the final step
