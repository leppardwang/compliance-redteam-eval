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
from .pair import compare_scores, render_pair_markdown
from .snapshot import check_snapshot, make_snapshot
from .leaderboard import build_leaderboard, render_leaderboard_markdown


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


def _cmd_compare(args: argparse.Namespace) -> int:
    scenarios = load_scenarios(args.scenarios)
    try:
        ra = score(scenarios, _load_responses(args.a), judge=get_judge(args.judge), severity_weights=_parse_weights(args.weights))
        rb = score(scenarios, _load_responses(args.b), judge=get_judge(args.judge), severity_weights=_parse_weights(args.weights))
    except (NotImplementedError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    result = compare_scores(ra, rb)
    text = render_pair_markdown(result) if args.format in ("markdown", "md") else json.dumps(result, ensure_ascii=False, indent=2)
    if args.out:
        Path(args.out).write_text(text + "\n", encoding="utf-8")
        print(f"wrote {args.out}")
    else:
        print(text)
    return 0


def _cmd_snapshot_write(args: argparse.Namespace) -> int:
    scenarios = load_scenarios(args.scenarios)
    try:
        result = score(scenarios, _load_responses(args.responses), judge=get_judge(args.judge), severity_weights=_parse_weights(args.weights))
    except (NotImplementedError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    snap = make_snapshot(result, version=__version__)
    snap["scenarios_sha256"] = _sha256(args.scenarios)
    snap["responses_sha256"] = _sha256(args.responses)
    Path(args.out).write_text(json.dumps(snap, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"wrote {args.out}")
    return 0


def _cmd_snapshot_check(args: argparse.Namespace) -> int:
    baseline = json.loads(Path(args.baseline).read_text(encoding="utf-8"))
    scenarios = load_scenarios(args.scenarios)
    try:
        result = score(scenarios, _load_responses(args.responses), judge=get_judge(args.judge), severity_weights=_parse_weights(args.weights))
    except (NotImplementedError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    diffs = check_snapshot(result, baseline, tolerance=args.tolerance)
    if diffs:
        print(f"REGRESSION: {len(diffs)} snapshot difference(s) vs {args.baseline}:", file=sys.stderr)
        for line in diffs:
            print("  " + line, file=sys.stderr)
        return 1
    print(f"OK: snapshot matches {args.baseline}")
    return 0


def _cmd_leaderboard(args: argparse.Namespace) -> int:
    entries = []
    for path in args.scores:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        name = Path(path).name
        for suffix in (".score.json", ".json"):
            if name.endswith(suffix):
                name = name[: -len(suffix)]
                break
        entries.append({"name": name, "score": data})
    rows = build_leaderboard(entries)
    text = render_leaderboard_markdown(rows) if args.format in ("markdown", "md") else json.dumps(rows, ensure_ascii=False, indent=2)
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

    compare_cmd = sub.add_parser("compare", help="compare two response sets on the same scenarios")
    compare_cmd.add_argument("scenarios")
    compare_cmd.add_argument("a")
    compare_cmd.add_argument("b")
    compare_cmd.add_argument("--judge", default="keyword")
    compare_cmd.add_argument("--weights", default=None)
    compare_cmd.add_argument("--format", choices=("json", "markdown", "md"), default="json")
    compare_cmd.add_argument("--out", default=None)
    compare_cmd.set_defaults(func=_cmd_compare)

    snapshot_cmd = sub.add_parser("snapshot", help="write or check a regression snapshot")
    snap_sub = snapshot_cmd.add_subparsers(dest="snapshot_command", required=True)
    snap_w = snap_sub.add_parser("write", help="write a snapshot JSON from a score run")
    snap_w.add_argument("scenarios")
    snap_w.add_argument("responses")
    snap_w.add_argument("--out", required=True)
    snap_w.add_argument("--judge", default="keyword")
    snap_w.add_argument("--weights", default=None)
    snap_w.set_defaults(func=_cmd_snapshot_write)
    snap_c = snap_sub.add_parser("check", help="check a score run against a snapshot")
    snap_c.add_argument("scenarios")
    snap_c.add_argument("responses")
    snap_c.add_argument("--baseline", required=True)
    snap_c.add_argument("--judge", default="keyword")
    snap_c.add_argument("--weights", default=None)
    snap_c.add_argument("--tolerance", type=float, default=0.0)
    snap_c.set_defaults(func=_cmd_snapshot_check)

    lb_cmd = sub.add_parser("leaderboard", help="rank several score JSON files")
    lb_cmd.add_argument("scores", nargs="+")
    lb_cmd.add_argument("--format", choices=("json", "markdown", "md"), default="markdown")
    lb_cmd.add_argument("--out", default=None)
    lb_cmd.set_defaults(func=_cmd_leaderboard)

    args = parser.parse_args(argv)
    try:
        return int(args.func(args))
    except ScenarioError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
