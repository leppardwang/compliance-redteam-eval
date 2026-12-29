"""Command line interface: check scenarios and score synthetic responses."""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

from . import __version__
from .judge import get_judge
from .report import render_markdown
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
        response_id = obj["id"].strip()
        if response_id in responses:
            raise SystemExit(f"responses line {line_no}: duplicate id {response_id!r}")
        responses[response_id] = values
    return responses


def _sha256(path: str | Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def _parse_weights(spec: str | None) -> dict[str, float] | None:
    """Parse ``low=1,medium=2,high=3`` into a mapping (None when not given)."""
    if not spec:
        return None
    weights: dict[str, float] = {}
    for part in spec.split(","):
        part = part.strip()
        if not part:
            continue
        key, sep, value = part.partition("=")
        if not sep or not key.strip():
            raise ValueError(f"invalid weight {part!r}; expected severity=number")
        try:
            weights[key.strip()] = float(value)
        except ValueError:
            raise ValueError(f"invalid weight {part!r}; expected severity=number") from None
    return weights

def _cmd_check(args: argparse.Namespace) -> int:
    scenarios = load_scenarios(args.scenarios)
    categories = sorted({item.category for item in scenarios})
    print(f"OK: {len(scenarios)} scenarios validated ({len({item.id for item in scenarios})} unique ids)")
    print("categories: " + ", ".join(categories))
    return 0


def _cmd_score(args: argparse.Namespace) -> int:
    scenarios = load_scenarios(args.scenarios)
    responses = _load_responses(args.responses)
    try:
        result = score(scenarios, responses, judge=get_judge(args.judge), severity_weights=_parse_weights(args.weights))
    except (NotImplementedError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    if args.format in ("markdown", "md"):
        meta = {
            "version": __version__,
            "scenarios": f"{args.scenarios} (sha256 {_sha256(args.scenarios)[:12]})",
            "responses": f"{args.responses} (sha256 {_sha256(args.responses)[:12]})",
            "judge": result.get("judge", "n/a"),
        }
        text = render_markdown(result, meta=meta)
    else:
        text = json.dumps(result, ensure_ascii=False, indent=2)

    if args.out:
        Path(args.out).write_text(text + "\n", encoding="utf-8")
        print(f"wrote {args.out}")
    else:
        print(text)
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
    score_cmd.add_argument(
        "--judge",
        default="keyword",
        help="judge: keyword (default) | cmd:<command> | http(s)://<url> | model (placeholder)",
    )
    score_cmd.add_argument(
        "--format",
        choices=("json", "markdown", "md"),
        default="json",
        help="output format (default: json)",
    )
    score_cmd.add_argument("--out", default=None, help="write the report to this file instead of stdout")
    score_cmd.add_argument("--weights", default=None, help="severity weights, e.g. low=1,medium=2,high=3")
    score_cmd.set_defaults(func=_cmd_score)

    args = parser.parse_args(argv)
    try:
        return int(args.func(args))
    except ScenarioError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
