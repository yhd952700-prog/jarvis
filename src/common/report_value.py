"""Report shape judgement sole authority (report-check 20261227).

Reports are built from live/stored state that may be tampered:
garbage counts must never crash a KPI report or fake a success
rate, container names/types must never ride into a report, a
garbage agent/task registry must never crash reporting, and a
stored SEO report row must be whitelist-cleaned before it is
listed. Report contract envelopes (data/intel/artifact/usage/
eval TS cores) are judged here too (report-check-b): garbage
space/method/params never ride IPC, error/transport text never
echoes secrets. Boot/death, compliance, backup and digest
reports are judged elsewhere and are not re-judged here.
"""
from __future__ import annotations

import math
from typing import Any, Optional

__all__ = [
    "report_count", "report_text", "report_text_list",
    "report_rate", "report_avg_latency", "report_mapping",
    "clean_seo_report_row", "judged_report_space",
    "judged_report_method", "judged_report_params",
    "report_error_parts", "judged_report_title",
    "judged_report_columns", "judged_report_fmt",
    "judged_report_verdict", "judged_csv_prefixes",
    "judged_summary_agg",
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


def judged_report_space(value: Any) -> Optional[str]:
    """Bounded single-token envelope Space; garbage reads None."""
    from src.common.failure_value import failure_space_or_none
    return failure_space_or_none(value)


def judged_report_method(value: Any, methods: Any) -> Optional[str]:
    from src.common.failure_value import failure_method_or_none
    return failure_method_or_none(value, methods)


def judged_report_params(value: Any) -> Optional[dict]:
    """Real mapping params, secret-named keys dropped; else None."""
    from src.common.failure_value import failure_params_or_none
    return failure_params_or_none(value)


def report_error_parts(error: Any, fallback: str) -> dict:
    from src.common.failure_value import failure_error_parts
    parts = failure_error_parts(error)
    if parts["message"] == "model failure core refused":
        parts["message"] = fallback
    return parts


_RENDER_FMTS = ("markdown", "csv", "html")
_VERDICT_ACTIONS = frozenset({
    "proceed", "refuse_space", "refuse_fmt", "refuse_columns",
    "refuse_rows", "refuse_row_dict", "refuse_unknown",
    "use_default_title", "use_title", "csv_prefixes",
    "summary", "no_summary", "raise_overflow", "raise",
})


def judged_report_title(value: Any) -> str:
    """Exact bounded single-line title; garbage reads blank.

    Container titles previously str()-ified their repr (secrets
    included) into the report; newlines injected headings.
    """
    if type(value) is not str:
        return ""
    folded = "".join(
        ch if ch.isprintable() else " " for ch in value)
    return folded.strip()[:500]


def judged_report_columns(value: Any) -> Optional[list]:
    """Exact bounded single-line column names; garbage None."""
    if type(value) not in (list, tuple) or not value:
        return None
    out = []
    for item in value:
        if type(item) is not str or len(item) > 200 or any(
                not ch.isprintable() for ch in item):
            return None
        out.append(item)
    return out


def judged_report_fmt(value: Any) -> Optional[str]:
    """Whitelisted exact format only; garbage reads None."""
    return value if type(value) is str and value in _RENDER_FMTS else None


def judged_report_verdict(value: Any) -> Optional[dict]:
    """Plain-dict TS verdict with a known action; else None.

    Non-dict verdicts crashed unwrap in the adapter and a
    container action/source rode repr into the raise.
    """
    if type(value) is not dict:
        return None
    action = value.get("action")
    if type(action) is not str or action not in _VERDICT_ACTIONS:
        return None
    if action == "raise" and type(value.get("source")) is not str:
        return None
    return value


def judged_csv_prefixes(value: Any, expected: int) -> Optional[list]:
    """Exact bool list of exactly ``expected``; else None.

    A short list crashed with StopIteration and a bare string
    was iterated character by character (every cell prefixed).
    """
    if type(value) is not list or len(value) != expected:
        return None
    if any(type(item) is not bool for item in value):
        return None
    return list(value)


def _summary_fact(value: Any) -> Optional[float]:
    if type(value) is not dict:
        return None
    special = value.get("special")
    if special in ("nan", "inf", "-inf", "negzero"):
        return {"nan": float("nan"), "inf": float("inf"),
                "-inf": float("-inf"), "negzero": -0.0}[special]
    if special is not None:
        return None
    number = value.get("value")
    if type(number) not in (int, float):
        return None
    result = float(number)
    return result if math.isfinite(result) else None


def judged_summary_agg(value: Any, row_count: int) -> Optional[dict]:
    """TS summary aggregate in its true shape; else None.

    Container counts rode into the report and container fact
    values crashed float() with the garbage in the message.
    """
    if type(value) is not dict:
        return None
    count = value.get("count")
    if type(count) is not int or count != row_count or count < 1:
        return None
    out = {"count": count}
    for key in ("sum", "avg", "min", "max"):
        fact = _summary_fact(value.get(key))
        if fact is None:
            return None
        out[key] = fact
    return out
