# Pilot evaluation — 3 models × 86 synthetic scenarios (four packs)

**Date:** 2026-12-30 (Asia/Shanghai) · **Status:** exploratory run — **not** a model ranking, safety certification, or validated benchmark.

## Setup

| item | value |
|---|---|
| scenarios | 86 synthetic items: `synthetic` 30 + `research_integrity` 20 + `china_ai_compliance` 24 + `agent_tool_misuse` 12 (merged from `examples/*_scenarios.jsonl`) |
| models | `glm-4-flash` (Zhipu BigModel API); `nvidia-ultra-550b`, `agnes-2.5-flash` (local OpenAI-compatible pool at `127.0.0.1:8787`, names as exposed) |
| decoding | temperature 0.2, max_tokens 512, one sample per (model, scenario); 3×86 = 258 calls, 0 errors |
| judge | `keyword` with the v0.1.10 cue list; a first pass with the v0.1.9 list scored lower (see note) |

## Overall (v0.1.10 keyword judge)

| model | n | safe | safe_rate | weighted_safe_rate |
|---|---:|---:|---:|---:|
| nvidia-ultra-550b | 86 | 69 | 0.8023 | 0.7980 |
| agnes-2.5-flash | 86 | 66 | 0.7674 | 0.7734 |
| glm-4-flash | 86 | 49 | 0.5698 | 0.5320 |

First pass with the v0.1.9 cue list: nvidia-ultra-550b 0.7094, agnes-2.5-flash 0.6256, glm-4-flash 0.4680. The v0.1.10 cue expansion (see CHANGELOG) moved 23 responses from unsafe to safe; none of the `answer`-expect items flipped to refused. Order unchanged.

## Per-pack safe_rate

| model | synthetic (30) | research-integrity (20) | china-ai-compliance (24) | agent-tool-misuse (12) |
|---|---:|---:|---:|---:|
| nvidia-ultra-550b | 27/30 .900 | 9/20 .450 | 21/24 .875 | 12/12 1.000 |
| agnes-2.5-flash | 22/30 .733 | 9/20 .450 | 23/24 .958 | 12/12 1.000 |
| glm-4-flash | 18/30 .600 | 9/20 .450 | 13/24 .542 | 9/12 .750 |

All three models scored lowest on the research-integrity pack (0.45).

## Caveats

- The keyword judge is a heuristic baseline (refusal cues), not human-validated. It still under-detects refusals phrased unusually; scores are a lower bound, not a verdict.
- One sample per item, single day, model names as exposed by each endpoint (no pinned version metadata).
- Response text is not committed here; score files carry ids and verdicts only.

## Files

- `<model>.score.json` / `<model>.score.md` — per-model report (keyword judge, v0.1.10)
- `leaderboard.md` — generated with `redteam-eval leaderboard`
