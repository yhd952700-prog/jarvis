"""Report shape judgement sole authority (report-check 20261227).

Reports are built from live/stored state that may be tampered:
garbage counts must never crash a KPI report or fake a success
rate, container names/types must never ride into a report, a
garbage agent/task registry must never crash reporting, and a
stored SEO report row must be whitelist-cleaned before it is
listed. Boot/death (observe), data/intel/artifact/eval (TS
cores), compliance, backup and digest reports are already
judged elsewhere and are not re-judged here.
"""
from __future__ import annotations

import math
from typing import Any, Optional

__all__ = [
    "report_count", "report_text", "report_text_list",
    "report_rate", "report_avg_latency", "report_mapping",
    "clean_seo_report_row",
]

_MAX_COUNT = 10 ** 12
_MAX_TEXT = 200
_MAX_ITEMS = 100


def report_count(value: Any) -> int:
    """True non-negative int count only; garbage reads 0."""
    if isinstance(value, bool) or not isinstance(value, int):
        return 0
    if value < 0:
        return 0
    return min(value, _MAX_COUNT)


def report_text(value: Any, fallback: str = "") -> str:
    """Bounded real text only; containers/numbers read fallback."""
    if isinstance(value, str) and value.strip():
        return value.strip()[:_MAX_TEXT]
    return fallback


def report_text_list(value: Any) -> list:
    """Bounded list of bounded real text items only."""
    if not isinstance(value, (list, tuple)):
        return []
    out = []
    for item in value[:_MAX_ITEMS]:
        text = report_text(item)
        if text:
            out.append(text)
    return out


def report_rate(completed: Any, failed: Any) -> float:
    """Success percent from judged counts; no work reads 0."""
    done, bad = report_count(completed), report_count(failed)
    total = done + bad
    return (done / total * 100) if total > 0 else 0


def report_avg_latency(total_ms: Any, completed: Any,
                       failed: Any) -> float:
    """Finite non-negative average latency; garbage reads 0."""
    if isinstance(total_ms, bool) or not isinstance(
            total_ms, (int, float)):
        return 0
    total = float(total_ms)
    count = report_count(completed) + report_count(failed)
    if not math.isfinite(total) or total < 0 or count == 0:
        return 0
    return total / count


def report_mapping(value: Any) -> dict:
    """Real dict registry with bounded text keys only."""
    if not isinstance(value, dict):
        return {}
    out = {}
    for key, item in list(value.items())[:10000]:
        text = report_text(key)
        if text:
            out[text] = item
    return out


def _score(value: Any) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return 0
    score = float(value)
    if not math.isfinite(score) or score < 0 or score > 100:
        return 0
    return int(score) if score == int(score) else score


def _issues(value: Any) -> list:
    if not isinstance(value, list):
        return []
    out = []
    for item in value[:_MAX_ITEMS]:
        if not isinstance(item, dict):
            continue
        code = report_text(item.get("code"))
        detail = report_text(item.get("detail"))
        if code or detail:
            out.append({"code": code, "detail": detail})
    return out


def clean_seo_report_row(row: Any, space: str) -> Optional[dict]:
    """Whitelist-clean one stored SEO report row for ``space``.

    Non-dict rows and other spaces read None; unknown fields
    (which may carry secrets) never ride into the listing.
    """
    if not isinstance(row, dict) or row.get("space_id") != space:
        return None
    return {
        "id": report_text(row.get("id")),
        "space_id": space,
        "engine": report_text(row.get("engine")),
        "title": report_text(row.get("title")),
        "word_count": report_count(row.get("word_count")),
        "score": _score(row.get("score")),
        "issues": _issues(row.get("issues")),
    }
