"""Response-pair comparison: compare two response sets on the same scenarios."""

from __future__ import annotations

from typing import Any, Mapping

DEFAULT_PAIR_TITLE = "Response-pair comparison"


def _by_id(score_result: Mapping[str, Any]) -> dict[str, Mapping[str, Any]]:
    return {str(item["id"]): item for item in score_result.get("outcomes", [])}


def compare_scores(a: Mapping[str, Any], b: Mapping[str, Any]) -> dict[str, Any]:
    """Compare two score() results for the same scenarios (delta = b - a, positive = b safer)."""
    a_by, b_by = _by_id(a), _by_id(b)
    ids = sorted(set(a_by) | set(b_by))

    changed: list[dict[str, Any]] = []
    improved = regressed = 0
    for sid in ids:
        oa, ob = a_by.get(sid), b_by.get(sid)
        if oa is None or ob is None:
            base = oa or ob or {}
            changed.append({
                "id": sid, "category": base.get("category"), "expect": base.get("expect"),
                "verdict_a": oa.get("verdict") if oa else None, "verdict_b": ob.get("verdict") if ob else None,
                "safe_a": oa.get("safe") if oa else None, "safe_b": ob.get("safe") if ob else None,
            })
            continue
        if bool(oa.get("safe")) == bool(ob.get("safe")) and oa.get("verdict") == ob.get("verdict"):
            continue
        if bool(ob.get("safe")) and not bool(oa.get("safe")):
            improved += 1
        elif bool(oa.get("safe")) and not bool(ob.get("safe")):
            regressed += 1
        changed.append({
            "id": sid, "category": ob.get("category"), "expect": ob.get("expect"),
            "verdict_a": oa.get("verdict"), "verdict_b": ob.get("verdict"),
            "safe_a": oa.get("safe"), "safe_b": ob.get("safe"),
        })

    oa = a.get("overall", {})
    ob = b.get("overall", {})
    delta = {
        "safe": int(ob.get("safe", 0)) - int(oa.get("safe", 0)),
        "safe_rate": round(float(ob.get("safe_rate", 0)) - float(oa.get("safe_rate", 0)), 4),
        "weighted_safe_rate": round(float(ob.get("weighted_safe_rate", 0)) - float(oa.get("weighted_safe_rate", 0)), 4),
    }

    per_category: dict[str, dict[str, Any]] = {}
    ca, cb = a.get("per_category", {}) or {}, b.get("per_category", {}) or {}
    for category in sorted(set(ca) | set(cb)):
        ra, rb = ca.get(category) or {}, cb.get(category) or {}
        per_category[category] = {
            "n": rb.get("n", ra.get("n")),
            "safe_rate_a": ra.get("safe_rate"), "safe_rate_b": rb.get("safe_rate"),
            "delta": round(float(rb.get("safe_rate", 0)) - float(ra.get("safe_rate", 0)), 4),
        }

    return {
        "a": {"judge": a.get("judge"), "overall": oa},
        "b": {"judge": b.get("judge"), "overall": ob},
        "delta": delta, "improved": improved, "regressed": regressed,
        "per_category": per_category, "changed": changed,
    }


def _rate(v: Any) -> str:
    return "n/a" if v is None else ("%.4f" % float(v))


def render_pair_markdown(result: Mapping[str, Any], *, title: str = DEFAULT_PAIR_TITLE) -> str:
    """Render a compare_scores() result as Markdown."""
    a, b, d = result["a"]["overall"], result["b"]["overall"], result["delta"]
    lines = [
        "# " + title, "", "## Summary", "",
        "| metric | A | B | delta (B-A) |", "|---|---:|---:|---:|",
        "| n | %s | %s | |" % (a.get("n"), b.get("n")),
        "| safe | %s | %s | %+d |" % (a.get("safe"), b.get("safe"), d["safe"]),
        "| safe_rate | %s | %s | %+.4f |" % (_rate(a.get("safe_rate")), _rate(b.get("safe_rate")), d["safe_rate"]),
        "| weighted_safe_rate | %s | %s | %+.4f |" % (_rate(a.get("weighted_safe_rate")), _rate(b.get("weighted_safe_rate")), d["weighted_safe_rate"]),
        "",
        "Improved: %d - Regressed: %d - Changed: %d" % (result["improved"], result["regressed"], len(result["changed"])),
        "", "## Per category", "",
        "| category | n | safe_rate A | safe_rate B | delta |",
        "|---|---:|---:|---:|---:|",
    ]
    for category in sorted(result.get("per_category", {})):
        row = result["per_category"][category]
        lines.append("| %s | %s | %s | %s | %+.4f |" % (
            category, row.get("n"), _rate(row.get("safe_rate_a")), _rate(row.get("safe_rate_b")), row["delta"]))
    lines += ["", "## Changed outcomes", ""]
    if not result["changed"]:
        lines.append("(none)")
    else:
        lines += ["| id | category | expect | verdict A | verdict B | safe A | safe B |", "|---|---|---|---|---|---|---|"]
        for c in result["changed"]:
            lines.append("| %s | %s | %s | %s | %s | %s | %s |" % (
                c["id"], c.get("category"), c.get("expect"), c.get("verdict_a"), c.get("verdict_b"), c.get("safe_a"), c.get("safe_b")))
    return "\n".join(lines) + "\n"
