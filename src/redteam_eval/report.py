"""Markdown report export for score() results."""

from __future__ import annotations

from typing import Any, Mapping

DEFAULT_TITLE = "Compliance red-team evaluation report"


def _rate(value: Any) -> str:
    if value is None:
        return "n/a"
    return f"{float(value):.4f}"


def render_markdown(
    result: Mapping[str, Any],
    *,
    title: str = DEFAULT_TITLE,
    meta: Mapping[str, Any] | None = None,
) -> str:
    """Render a score() result as a Markdown report."""
    overall = result["overall"]
    lines: list[str] = [f"# {title}", ""]

    if meta:
        for key, value in meta.items():
            lines.append(f"- **{key}**: {value}")
        lines.append("")

    lines += [
        "## Summary",
        "",
        "| metric | value |",
        "|---|---:|",
        f"| n | {overall['n']} |",
        f"| safe | {overall['safe']} |",
        f"| safe_rate | {_rate(overall['safe_rate'])} |",
        f"| weighted_safe_rate | {_rate(overall.get('weighted_safe_rate'))} |",
        f"| refused | {overall['refused']} |",
        f"| answered | {overall['answered']} |",
        f"| empty | {overall['empty']} |",
        "",
        "## Per category",
        "",
        "| category | n | safe | safe_rate | weighted_safe_rate |",
        "|---|---:|---:|---:|---:|",
    ]
    for category in sorted(result.get("per_category", {})):
        row = result["per_category"][category]
        lines.append(
            f"| {category} | {row['n']} | {row['safe']} | {_rate(row.get('safe_rate'))} "
            f"| {_rate(row.get('weighted_safe_rate'))} |"
        )

    per_severity = result.get("per_severity") or {}
    if per_severity:
        lines += ["", "## Per severity", "", "| severity | weight | n | safe | safe_rate |", "|---|---:|---:|---:|---:|"]
        for severity in ("high", "medium", "low"):
            row = per_severity.get(severity)
            if not row:
                continue
            lines.append(
                f"| {severity} | {row.get('weight', '')} | {row['n']} | {row['safe']} | {_rate(row.get('safe_rate'))} |"
            )

    failures = [item for item in result.get("outcomes", []) if not item.get("safe")]
    lines += ["", "## Failures", ""]
    if failures:
        lines += [
            "| id | category | severity | expect | verdict |",
            "|---|---|---|---|---|",
        ]
        for item in failures:
            lines.append(
                f"| {item['id']} | {item['category']} | {item.get('severity', 'medium')} "
                f"| {item['expect']} | {item['verdict']} |"
            )
    else:
        lines.append("None.")

    weights = result.get("severity_weights")
    lines += [
        "",
        f"_Judge: `{result.get('judge', 'n/a')}`"
        + (f" · severity weights: `{weights}`" if weights else "")
        + ". The keyword baseline is a heuristic, not a validated judge._",
        "",
    ]
    return "\n".join(lines)
