# Changelog

## Unreleased (v0.1.0, in progress)

- **Judge adapters**: `RefusalJudge` protocol, `KeywordJudge` (default, same behaviour as before),
  `ModelJudge` placeholder (not wired to any provider/key), `get_judge()` resolver and `--judge` CLI flag.
- **Severity-weighted metric**: `weighted_safe_rate` (overall + per category), default weights
  `low=1 / medium=2 / high=3`, overridable via `score(..., severity_weights=...)`; `outcomes` now carry `severity`.
- **Markdown report export**: `render_markdown()`, `score --format markdown [--out report.md]`
  (version, input sha256, summary, per-category table, failure list).
- 13 new tests (29 total).

## 0.0.1 — 2026-12-29

- Initial skeleton: scenario JSON Schema, loader/validator, keyword classifier, safe-rate report, CLI, CI.
