# Roadmap

## v0.1.0 — released 2026-12-29 ✅

- [x] pluggable judge adapters: `RefusalJudge` protocol, `KeywordJudge` (default), `ModelJudge` placeholder (no provider / no key)
- [x] severity-weighted metrics: `weighted_safe_rate` (low=1 / medium=2 / high=3, overridable)
- [x] Markdown report export: `--format markdown`, `--out report.md`
- [x] 30 synthetic scenarios: 15 zh / 15 en, 5 per category across all six categories, 19 refuse + 11 answer, matching responses
- [x] tests: 37 unittest cases; CI on Python 3.10 / 3.12

## v0.1.1 (next)

- [x] model-backed judge behind a pluggable adapter (command or HTTP); API keys only from env, never in the repo
- [x] per-severity breakdown in the report
- [x] CLI flag for custom weights (`--weights low=1,medium=2,high=3`)
- [x] detect duplicate ids in the responses JSONL instead of silently overwriting
- [ ] optional English-only README quickstart examples

## Later

- response-pair analysis (compare two responses)
- CI regression snapshots
- a small synthetic leaderboard format
