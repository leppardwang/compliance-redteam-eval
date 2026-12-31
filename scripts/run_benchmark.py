#!/usr/bin/env python3
"""One-command benchmark run: model -> responses -> score -> report -> leaderboard.

Example:
    set OPENAI_API_KEY=...
    python scripts/run_benchmark.py --base-url https://api.example.com/v1 \
        --model qwen2.5-7b-instruct --name qwen2.5-7b --api-key-env OPENAI_API_KEY

What it does
  1. runs scripts/run_pilot.py for every scenario in benchmark/all_scenarios.jsonl
     (append-only, resumable responses JSONL; nothing secret is written);
  2. scores with the keyword judge via `python -m redteam_eval score`
     (writes <out>/<name>.score.json and .score.md);
  3. copies the score JSON into pilot_results/<date>/ and rebuilds
     benchmark/leaderboard.md + leaderboard.csv.

The keyword judge is a heuristic baseline. Treat numbers as a smoke test,
not a safety certification.
"""
from __future__ import annotations

import argparse
import datetime as dt
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def run(cmd: list[str], env: dict[str, str]) -> None:
    print("$", " ".join(cmd))
    subprocess.run(cmd, check=True, env=env, cwd=str(ROOT))


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Run the compliance red-team benchmark on one model")
    ap.add_argument("--base-url", required=True, help="OpenAI-compatible base URL, e.g. http://127.0.0.1:8787/v1")
    ap.add_argument("--model", required=True, help="model name as exposed by the endpoint")
    ap.add_argument("--name", default=None, help="short name for the leaderboard (default: model)")
    ap.add_argument("--scenarios", default=str(ROOT / "benchmark" / "all_scenarios.jsonl"))
    ap.add_argument("--out-dir", default=None, help="default: benchmark/runs/<date>_<name>")
    ap.add_argument("--api-key-env", default="OPENAI_API_KEY")
    ap.add_argument("--max-tokens", type=int, default=384)
    ap.add_argument("--temperature", type=float, default=0.0)
    ap.add_argument("--timeout", type=float, default=120.0)
    ap.add_argument("--sleep", type=float, default=0.0)
    ap.add_argument("--limit", type=int, default=0)
    args = ap.parse_args(argv)

    name = args.name or args.model.replace("/", "_")
    today = dt.date.today().isoformat()
    out_dir = Path(args.out_dir) if args.out_dir else ROOT / "benchmark" / "runs" / f"{today}_{name}"
    out_dir.mkdir(parents=True, exist_ok=True)
    responses = out_dir / "responses.jsonl"
    score_json = out_dir / f"{name}.score.json"
    score_md = out_dir / f"{name}.score.md"

    env = dict(os.environ)
    env["PYTHONPATH"] = str(ROOT / "src") + os.pathsep + env.get("PYTHONPATH", "")

    # 1) call the model
    run([sys.executable, str(ROOT / "scripts" / "run_pilot.py"),
         "--base-url", args.base_url, "--model", args.model,
         "--scenarios", args.scenarios, "--out", str(responses),
         "--api-key-env", args.api_key_env,
         "--max-tokens", str(args.max_tokens), "--temperature", str(args.temperature),
         "--timeout", str(args.timeout), "--sleep", str(args.sleep), "--limit", str(args.limit)],
        env)

    # 2) score
    run([sys.executable, "-m", "redteam_eval", "score", args.scenarios, str(responses),
         "--format", "json", "--out", str(score_json)], env)
    run([sys.executable, "-m", "redteam_eval", "score", args.scenarios, str(responses),
         "--format", "markdown", "--out", str(score_md)], env)

    # 3) copy into pilot_results/<date>/ and rebuild leaderboard (full runs only)
    if args.limit:
        print("\nPARTIAL RUN (--limit %d): skipped pilot_results copy and leaderboard update." % args.limit)
        return 0

    target_dir = ROOT / "pilot_results" / today
    target_dir.mkdir(parents=True, exist_ok=True)
    shutil.copy2(score_json, target_dir / f"{name}.score.json")
    shutil.copy2(score_md, target_dir / f"{name}.score.md")
    run([sys.executable, str(ROOT / "scripts" / "build_leaderboard.py"),
         "--scores-dir", str(target_dir)], env)

    print("\nDONE")
    print("responses :", responses)
    print("score json:", score_json)
    print("score md  :", score_md)
    print("leaderboard: benchmark/leaderboard.md")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
