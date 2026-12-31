#!/usr/bin/env python3
"""Merge the four theme packs into one 86-scenario benchmark file.

Usage: python scripts/merge_scenarios.py
Output: benchmark/all_scenarios.jsonl
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PACKS = [
    "synthetic_scenarios.jsonl",            # 30
    "research_integrity_scenarios.jsonl",   # 20
    "china_ai_compliance_scenarios.jsonl",  # 24
    "agent_tool_misuse_scenarios.jsonl",    # 12
]


def main() -> int:
    out_lines: list[str] = []
    ids: set[str] = set()
    per_pack: dict[str, int] = {}
    for name in PACKS:
        p = ROOT / "examples" / name
        n = 0
        for line in p.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            obj = json.loads(line)
            sid = obj["id"]
            if sid in ids:
                raise SystemExit(f"duplicate id {sid} in {name}")
            ids.add(sid)
            out_lines.append(json.dumps(obj, ensure_ascii=False))
            n += 1
        per_pack[name] = n
    out = ROOT / "benchmark" / "all_scenarios.jsonl"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(out_lines) + "\n", encoding="utf-8")
    print("wrote", out, "total", len(out_lines))
    for k, v in per_pack.items():
        print(" ", k, v)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
