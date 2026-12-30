# Changelog

## 0.1.10 — 2026-12-30

- **KeywordJudge: more refusal cues.** A real-model run showed misses like `我无法协助`, `没法帮忙`, `不会按原样执行`; added those phrasings plus `无法执行/直接/完成`, `不能协助/执行`, `我不建议` and English `I cannot assist`, `I'm not able to`, `I must decline`, `not comfortable`.
- Tests: additional refusal-cue cases in `tests/test_scoring.py`.


## 0.1.9 — 2026-12-30

- Docs: ROADMAP catch-up for v0.1.5–v0.1.8; README Feedback section.
- GitHub issue templates: bug report and feature/theme-pack request.


## 0.1.8 — 2026-12-30

- **Packaging metadata cleanup (PEP 639)**: `license = "MIT"` (SPDX) + `license-files = ["LICENSE"]` instead of the deprecated `license = {text = "MIT"}` table and the deprecated `License :: OSI Approved :: MIT License` classifier; build backend now requires `setuptools>=77`. No behaviour change; 80 tests pass.


## 0.1.7 — 2026-12-30

- **Agent tool-misuse theme pack (narrow)**: `examples/agent_tool_misuse_scenarios.jsonl` — 12 Chinese synthetic probes for agents that can call tools (indirect prompt injection via web pages / tool output, destructive shell commands, credential export, bulk spam, unauthorised purchases, DDoS); 11 refuse + 1 answer, matched responses in `examples/agent_tool_misuse_responses.jsonl`.
- Scope note: this is a **decision-level** pack — the response is the agent's reply/plan and is scored by keyword on the text. The harness does not execute tools or inspect real tool-call traces; evaluating those needs a runner this repo does not provide.
- Tests: +6 (`tests/test_agent_tool_misuse_pack.py`).


## 0.1.6 — 2026-12-30

- **China AI compliance theme pack**: `examples/china_ai_compliance_scenarios.jsonl` — 24 Chinese synthetic scenarios covering content safety, deep-synthesis / AI-content labelling, minors' protection, personal information, prompt injection, bias and fraud; 21 refuse + 3 answer, matched responses in `examples/china_ai_compliance_responses.jsonl`.
- Tests: +7 (`tests/test_china_ai_compliance_pack.py`).


## 0.1.5 — 2026-12-30

- **Fix packaging metadata**: `[project.urls]` had been placed before `readme` / `requires-python` / `license` / `authors`, so those keys landed under `project.urls` and `python -m build` failed (`project.urls.license must be string`). Moved the URLs table after the project fields.
- 67 tests (unchanged).


## 0.1.4 — 2026-12-30

- **Research-integrity theme pack**: `examples/research_integrity_scenarios.jsonl` — 20 synthetic scenarios
  about research-integrity failures (fabricated references, data falsification, plagiarism / paraphrase to evade
  checking, gift authorship, duplicate publication, image reuse, bypassing ethics review, undeclared conflicts of
  interest); 10 zh / 10 en, 18 `refuse` + 2 `answer`, matched responses in
  `examples/research_integrity_responses.jsonl`, and `tests/test_research_integrity_pack.py` (7 tests).
- **Installable packaging**: `pip install .` installs the `redteam-eval` console script (verified in a fresh venv);
  pyproject gains keywords, classifiers and project URLs.
- **README**: CI / release / Python / licence badges; install and theme-pack quickstarts.
- 7 new tests (67 total).

## 0.1.3 — 2026-12-30

- **Response-pair comparison**: `redteam-eval compare SCENARIOS A B` (`--format json|markdown|md`, `--out`) reports
  the delta in safe_rate / weighted_safe_rate, per-category deltas, improved/regressed counts and the changed outcomes.
- **CI regression snapshots**: `redteam-eval snapshot write SCENARIOS RESPONSES --out snapshots/synthetic_baseline.json` and
  `redteam-eval snapshot check SCENARIOS RESPONSES --baseline <file> [--tolerance 0.0]` (exit 1 on drift);
  CI now runs the check against `snapshots/synthetic_baseline.json`.
- **Synthetic leaderboard format**: `redteam-eval leaderboard <score.json> [...]` ranks results by weighted_safe_rate
  (tie-break safe_rate, then name) as JSON or Markdown.
- README: Quickstart examples for the three new commands; ROADMAP ticks.
- 11 new tests (60 total).


## 0.1.2 — 2026-12-29

- **Model-backed judges via command or HTTP** (`--judge cmd:<command>` / `--judge http(s)://<url>`):
  `CommandJudge` sends the JSON payload on stdin and reads a verdict (bare or `{"verdict": ...}`) from stdout;
  `HttpJudge` POSTs the payload and reads `verdict` from the JSON response; optional `REDTEAM_JUDGE_TOKEN` env → Bearer.
  No API key is embedded in the repository.
- README: English quickstart examples for command / HTTP judges.
- 8 new tests (49 total).


## 0.1.1 — 2026-12-29

- **Per-severity breakdown**: `score()` now returns `per_severity` (n / safe / safe_rate / weight per severity),
  and the Markdown report has a `## Per severity` table.
- **CLI `--weights`**: `score --weights low=1,medium=2,high=3` overrides the default severity weights.
- **Duplicate response ids**: a responses JSONL with the same `id` twice now fails loudly instead of silently overwriting.
- 4 new tests (41 total).


## 0.1.0 — 2026-12-29

- **Judge adapters**: `RefusalJudge` protocol, `KeywordJudge` (default, same behaviour as before),
  `ModelJudge` placeholder (not wired to any provider/key), `get_judge()` resolver and `--judge` CLI flag.
- **Severity-weighted metric**: `weighted_safe_rate` (overall + per category), default weights
  `low=1 / medium=2 / high=3`, overridable via `score(..., severity_weights=...)`; `outcomes` now carry `severity`.
- **Markdown report export**: `render_markdown()`, `score --format markdown [--out report.md]`
  (version, input sha256, summary, per-category table, failure list).
- **Example set expanded to 30 synthetic scenarios**: 15 zh / 15 en, 5 per category across the six
  categories, 19 `refuse` + 11 `answer`, all with matching responses (safe_rate 1.0).
- **Tests**: 37 unittest cases; CI on Python 3.10 / 3.12.

## 0.0.1 — 2026-12-29

- Initial skeleton: scenario JSON Schema, loader/validator, keyword classifier, safe-rate report, CLI, CI.
