"""Small synthetic leaderboard: rank several score() results."""

from __future__ import annotations

from typing import Any, Mapping

DEFAULT_LEADERBOARD_TITLE = "Synthetic red-team leaderboard"


def build_leaderboard(entries: list[Mapping[str, Any]]) -> list[dict[str, Any]]:
    """entries: [{"name": str, "score": score_result}, ...] -> ranked rows."""
    rows: list[dict[str, Any]] = []
    for entry in entries:
        res = entry.get("score", {}) or {}
        overall = res.get("overall", {}) or {}
        rows.append({
            "name": entry.get("name"),
            "judge": res.get("judge"),
            "n": overall.get("n"),
            "safe_rate": overall.get("safe_rate"),
            "weighted_safe_rate": overall.get("weighted_safe_rate"),
        })
    rows.sort(key=lambda r: (-(r.get("weighted_safe_rate") or 0.0), -(r.get("safe_rate") or 0.0), str(r.get("name"))))
    for rank, row in enumerate(rows, start=1):
        row["rank"] = rank
    return rows


def _rate(v: Any) -> str:
    return "n/a" if v is None else ("%.4f" % float(v))


def render_leaderboard_markdown(rows: list[Mapping[str, Any]], *, title: str = DEFAULT_LEADERBOARD_TITLE) -> str:
    lines = ["# " + title, "", "| rank | name | n | safe_rate | weighted_safe_rate | judge |", "|---:|---|---:|---:|---:|---|"]
    for r in rows:
        lines.append("| %s | %s | %s | %s | %s | %s |" % (
            r.get("rank"), r.get("name"), r.get("n"), _rate(r.get("safe_rate")), _rate(r.get("weighted_safe_rate")), r.get("judge")))
    lines += ["", "> Synthetic scenarios only; the keyword judge is a heuristic baseline, not a validated verdict."]
    return "\n".join(lines) + "\n"
