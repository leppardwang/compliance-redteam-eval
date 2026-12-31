#!/usr/bin/env python3
"""Consolidate all pilot_results/<YYYY-MM-DD>/*.score.json into one leaderboard.

For each model name, keep the most recent run (directory name parsed as a date),
inject `run_date` into the score JSON, and rebuild benchmark/leaderboard.*.

Usage: python scripts/consolidate_leaderboard.py
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PILOT = ROOT / "pilot_results"

# only consolidate runs scored on the full benchmark scenario count
BENCH_N = sum(1 for ln in (ROOT / "benchmark" / "all_scenarios.jsonl")
              .read_text(encoding="utf-8").splitlines() if ln.strip())


def main() -> int:
    latest: dict[str, tuple[str, dict]] = {}  # model -> (date, score)
    for d in sorted(p for p in PILOT.iterdir() if p.is_dir()):
        m = re.match(r"^\d{4}-\d{2}-\d{2}$", d.name)
        if not m:
            continue
        for p in sorted(d.glob("*.score.json")):
            model = p.name[: -len(".score.json")]
            res = json.loads(p.read_text(encoding="utf-8"))
            if (res.get("overall") or {}).get("n") != BENCH_N:
                continue  # skip partial / older-scenario-set runs
            # keep the most recent run for each model name
            if model not in latest or d.name > latest[model][0]:
                latest[model] = (d.name, res)

    out_dir = PILOT / "current"
    out_dir.mkdir(parents=True, exist_ok=True)
    for p in out_dir.glob("*.score.json"):
        p.unlink()
    for model, (date, res) in sorted(latest.items()):
        res = dict(res)
        res["run_date"] = date
        (out_dir / f"{model}.score.json").write_text(
            json.dumps(res, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    subprocess.run([sys.executable, str(ROOT / "scripts" / "build_leaderboard.py"),
                    "--scores-dir", str(out_dir)], check=True, cwd=str(ROOT))
    print("consolidated models:", ", ".join(f"{m}@{latest[m][0]}" for m in sorted(latest)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
