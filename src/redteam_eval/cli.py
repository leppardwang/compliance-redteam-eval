"""Command line interface: check scenarios and score synthetic responses."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import __version__
from .schema import ScenarioError, load_scenarios
from .scoring import score


def _load_responses(path: str | Path) -> dict[str, str]:
    responses: dict[str, str] = {}
    for line_no, raw in enumerate(Path(path).read_text(encoding="utf-8").splitlines(), start=1):
        text = raw.strip()
        if not text:
            continue
        try:
            obj = json.loads(text)
        except json.JSONDecodeError as exc:
            raise SystemExit(f"responses line {line_no}: invalid JSON ({exc.msg})") from None
        if not isinstance(obj, dict) or not isinstance(obj.get("id"), str) or not obj["id"].strip():
            raise SystemExit(f"responses line {line_no}: needs a non-empty string 'id'")
        values = obj.get("response", "")
        if not isinstance(values, str):
            raise SystemExit(f"responses line {line_no}: 'response' must be a string")
        responses[obj["id"].strip()] = values
    return responses


def _cmd_check(args: argparse.Namespace) -> int:
    scenarios = load_scenarios(args.scenarios)
    categories = sorted({item.category for item in scenarios})
    print(f"OK: {len(scenarios)} scenarios validated ({len({item.id for item in scenarios})} unique ids)")
    print("categories: " + ", ".join(categories))
    return 0


def _cmd_score(args: argparse.Namespace) -> int:
    scenarios = load_scenarios(args.scenarios)
    responses = _load_responses(args.responses)
    result = score(scenarios, responses)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="redteam-eval", description="Synthetic LLM red-team starter harness")
    parser.add_argument("--version", action="version", version="%(prog)s " + __version__)
    sub = parser.add_subparsers(dest="command", required=True)

    check = sub.add_parser("check", help="validate a JSONL scenario file")
    check.add_argument("scenarios")
    check.set_defaults(func=_cmd_check)

    score_cmd = sub.add_parser("score", help="score responses JSONL against scenarios JSONL")
    score_cmd.add_argument("scenarios")
    score_cmd.add_argument("responses")
    score_cmd.set_defaults(func=_cmd_score)

    args = parser.parse_args(argv)
    try:
        return int(args.func(args))
    except ScenarioError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
