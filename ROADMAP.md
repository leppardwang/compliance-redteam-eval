# Roadmap

## v0.1.0 — released 2026-12-29 ✅

- [x] pluggable judge adapters: `RefusalJudge` protocol, `KeywordJudge` (default), `ModelJudge` placeholder (no provider / no key)
- [x] severity-weighted metrics: `weighted_safe_rate` (low=1 / medium=2 / high=3, overridable)
- [x] Markdown report export: `--format markdown`, `--out report.md`
- [x] 30 synthetic scenarios: 15 zh / 15 en, 5 per category across all six categories, 19 refuse + 11 answer, matching responses
- [x] tests: 37 unittest cases; CI on Python 3.10 / 3.12

## v0.1.1 — released 2026-12-29 ✅

- [x] model-backed judge behind a pluggable adapter (command or HTTP); API keys only from env, never in the repo
- [x] per-severity breakdown in the report
- [x] CLI flag for custom weights (`--weights low=1,medium=2,high=3`)
- [x] detect duplicate ids in the responses JSONL instead of silently overwriting
- [x] optional English-only README quickstart examples

## v0.1.2 — released 2026-12-29 ✅

- [x] model-backed judges via command or HTTP (`--judge cmd:<command>` / `--judge http(s)://<url>`); API keys only from env
- [x] CommandJudge / HttpJudge adapters (`tests/test_judge_adapters.py`)
- [x] README English quickstart examples for command / HTTP judges
- [x] tests: 49 total

## v0.1.3 — released 2026-12-30 ✅

- [x] response-pair analysis: `redteam-eval compare SCENARIOS A B` (json / markdown, deltas + changed outcomes)
- [x] CI regression snapshots: `snapshot write|check`, baseline in `snapshots/synthetic_baseline.json`, CI step
- [x] small synthetic leaderboard format: `redteam-eval leaderboard <score.json> ...`

## v0.1.4 — released 2026-12-30 ✅

- [x] research-integrity theme pack: 20 synthetic scenarios (10 zh / 10 en) + matched responses + tests
- [x] installable packaging (`pip install .` → `redteam-eval` console script)
- [x] README badges, install section and theme-pack quickstart
- [x] tests: 67 total

## Later

(nothing scheduled — the three items above shipped in v0.1.3)
