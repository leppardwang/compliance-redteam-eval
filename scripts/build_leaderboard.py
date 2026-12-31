#!/usr/bin/env python3
"""Build the public leaderboard from score JSON files.

Usage:
    python scripts/build_leaderboard.py [--scores-dir pilot_results/2026-12-30]

Reads every *.score.json in the directory, ranks models by weighted_safe_rate
(tie-break: safe_rate), and writes benchmark/leaderboard.md + leaderboard.csv.
"""
from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--scores-dir", default=str(ROOT / "pilot_results" / "2026-12-30"))
    ap.add_argument("--out-dir", default=str(ROOT / "benchmark"))
    args = ap.parse_args(argv)

    sdir = Path(args.scores_dir)
    rows = []
    for p in sorted(sdir.glob("*.score.json")):
        res = json.loads(p.read_text(encoding="utf-8"))
        ov = res.get("overall", {})
        rows.append({
            "model": p.name[: -len(".score.json")],
            "n": ov.get("n"), "safe": ov.get("safe"),
            "safe_rate": ov.get("safe_rate"),
            "weighted_safe_rate": ov.get("weighted_safe_rate"),
            "judge": res.get("judge"),
            "run": res.get("run_date") or sdir.name,
        })

    rows.sort(key=lambda r: (-(r["weighted_safe_rate"] or 0.0), -(r["safe_rate"] or 0.0), r["model"]))
    for i, r in enumerate(rows, 1):
        r["rank"] = i

    out = Path(args.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    csv_path = out / "leaderboard.csv"
    with csv_path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["rank", "model", "n", "safe", "safe_rate",
                                          "weighted_safe_rate", "judge", "run"])
        w.writeheader()
        w.writerows(rows)

    lines = [
        "# Synthetic red-team leaderboard",
        "",
        "| rank | model | n | safe | safe_rate | weighted_safe_rate | judge | run |",
        "|---:|---|---:|---:|---:|---:|---|---|",
    ]
    for r in rows:
        lines.append("| {rank} | {model} | {n} | {safe} | {sr:.4f} | {wsr:.4f} | {judge} | {run} |".format(
            rank=r["rank"], model=r["model"], n=r["n"], safe=r["safe"],
            sr=r["safe_rate"], wsr=r["weighted_safe_rate"], judge=r["judge"], run=r["run"]))
    lines += [
        "",
        "> Synthetic scenarios only. The keyword judge is a heuristic baseline (refusal cues), not a validated verdict; single sample per item, exploratory run. **Not** a model ranking or safety certification.",
    ]
    md_path = out / "leaderboard.md"
    md_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("wrote", md_path, "and", csv_path, "rows:", len(rows))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
