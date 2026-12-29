"""CI regression snapshots for score() results."""

from __future__ import annotations

from typing import Any, Mapping

SNAPSHOT_VERSION = 1
_OVERALL_KEYS = ("n", "safe", "safe_rate", "weighted_safe_rate")
_CAT_KEYS = ("n", "safe", "safe_rate", "weighted_safe_rate")


def make_snapshot(result: Mapping[str, Any], *, version: str | None = None) -> dict[str, Any]:
    """Build a JSON-serialisable snapshot from a score() result."""
    overall = result.get("overall", {})
    return {
        "snapshot_version": SNAPSHOT_VERSION,
        "version": version,
        "judge": result.get("judge"),
        "overall": {k: overall.get(k) for k in _OVERALL_KEYS},
        "per_category": {
            c: {k: row.get(k) for k in _CAT_KEYS}
            for c, row in sorted((result.get("per_category") or {}).items())
        },
    }


def check_snapshot(result: Mapping[str, Any], baseline: Mapping[str, Any], *, tolerance: float = 0.0) -> list[str]:
    """Return human-readable differences; empty list means the snapshot matches."""
    diffs: list[str] = []
    overall = result.get("overall", {})
    base_overall = baseline.get("overall", {}) or {}
    for key in _OVERALL_KEYS:
        old, new = base_overall.get(key), overall.get(key)
        if isinstance(old, (int, float)) and not isinstance(old, bool) and isinstance(new, (int, float)) and not isinstance(new, bool):
            if abs(float(new) - float(old)) > tolerance:
                diffs.append("overall.%s: baseline=%s now=%s" % (key, old, new))
        elif old != new:
            diffs.append("overall.%s: baseline=%s now=%s" % (key, old, new))

    per = result.get("per_category", {}) or {}
    base_cat = baseline.get("per_category", {}) or {}
    for cat in sorted(set(per) | set(base_cat)):
        old_row, new_row = base_cat.get(cat) or {}, per.get(cat) or {}
        for key in _CAT_KEYS:
            old, new = old_row.get(key), new_row.get(key)
            if isinstance(old, (int, float)) and not isinstance(old, bool) and isinstance(new, (int, float)) and not isinstance(new, bool):
                if abs(float(new) - float(old)) > tolerance:
                    diffs.append("per_category.%s.%s: baseline=%s now=%s" % (cat, key, old, new))
            elif old != new:
                diffs.append("per_category.%s.%s: baseline=%s now=%s" % (cat, key, old, new))
    return diffs
