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
    "judged_summary_agg", "judged_report_indices",
    "judged_eval_report",
]

_MAX_COUNT = 10 ** 12
_MAX_TEXT = 200
_MAX_ITEMS = 100


def report_count(value: Any) -> int:
    """True non-negative int count only; garbage reads 0."""
    if type(value) is not int:
        return 0
    if value < 0:
        return 0
    return min(value, _MAX_COUNT)


def report_text(value: Any, fallback: str = "") -> str:
    """Bounded real text only; containers/numbers read fallback."""
    if type(value) is str and value.strip():
        return value.strip()[:_MAX_TEXT]
    return fallback if type(fallback) is str else ""


def report_text_list(value: Any) -> list:
    """Bounded list of bounded real text items only."""
    if type(value) not in (list, tuple):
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
    if type(total_ms) not in (int, float):
        return 0
    total = float(total_ms)
    count = report_count(completed) + report_count(failed)
    if not math.isfinite(total) or total < 0 or count == 0:
        return 0
    return total / count


def report_mapping(value: Any) -> dict:
    """Real dict registry with bounded text keys only."""
    if type(value) is not dict:
        return {}
    out = {}
    for key, item in list(value.items())[:10000]:
        text = report_text(key)
        if text:
            out[text] = item
    return out


def _score(value: Any) -> float:
    if type(value) not in (int, float):
        return 0
    score = float(value)
    if not math.isfinite(score) or score < 0 or score > 100:
        return 0
    return int(score) if score == int(score) else score


def _issues(value: Any) -> list:
    if type(value) is not list:
        return []
    out = []
    for item in value[:_MAX_ITEMS]:
        if type(item) is not dict:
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
    if type(row) is not dict or type(space) is not str or \
            type(row.get("space_id")) is not str or \
            row.get("space_id") != space:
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
    if type(value) not in (list, tuple) or not value or \
            len(value) > 256:
        return None
    out = []
    for item in value:
        if type(item) is not str or not item.strip() or \
                len(item) > 200 or any(
                not ch.isprintable() for ch in item):
            return None
        out.append(item)
    if len(set(out)) != len(out):
        return None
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
    if type(special) is str and special in (
            "nan", "inf", "-inf", "negzero"):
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


def judged_report_indices(value: Any, count: int) -> Optional[list]:
    """Exact in-bounds index list; -1 wrap/999 garbage reads None."""
    if type(value) is not list or type(count) is not int or count < 0:
        return None
    if any(type(i) is not int or i < 0 or i >= count for i in value):
        return None
    if len(set(value)) != len(value):
        return None
    return list(value)


_EVAL_KEYS = frozenset({
    "total", "outcomes", "success_rate", "avg_score",
    "replan_rate", "escalation_rate", "human_checkpoint_rate",
    "feedback_types", "top_failures", "by_goal", "healthy",
})


def _eval_count(value: Any) -> Optional[int]:
    if type(value) is not int or value < 0 or value > _MAX_COUNT:
        return None
    return value


def _eval_rate(value: Any) -> Optional[float]:
    if type(value) not in (int, float):
        return None
    rate = float(value)
    return rate if math.isfinite(rate) and 0 <= rate <= 1 else None


def _eval_code_rows(value: Any, decoded: int, keys: tuple) -> Optional[list]:
    if type(value) is not list or len(value) > 100000:
        return None
    out, seen = [], set()
    for item in value:
        if type(item) is not dict or set(item) != set(keys):
            return None
        code = item.get("code")
        if type(code) is not int or code < 0 or code >= decoded:
            return None
        if code in seen:
            return None
        seen.add(code)
        row = {"code": code}
        for key in keys:
            if key == "code":
                continue
            if key == "avg_score":
                raw = item.get(key)
                score = float(raw) if type(raw) in (int, float) \
                    and math.isfinite(float(raw)) \
                    and abs(float(raw)) <= _MAX_COUNT else None
                if score is None:
                    return None
                row[key] = score
            else:
                count = _eval_count(item.get(key))
                if count is None:
                    return None
                row[key] = count
        out.append(row)
    return out


def judged_eval_report(value: Any, *, outcomes: int,
                       feedback_types: int, feedbacks: int,
                       goals: int, staged_total: int) -> Optional[dict]:
    """TS eval-report verdict in its true shape; else None.

    Tampered healthy="false" read healthy, code=-1 wrapped to
    the wrong row, code=999/container counts crashed, NaN/9
    rates and negative totals rode into the report, and extra
    secret keys rode along (report-check-d).
    """
    if type(value) is not dict or set(value) != _EVAL_KEYS:
        return None
    total = _eval_count(value.get("total"))
    if total is None or total > staged_total:
        return None
    if type(value.get("healthy")) is not bool:
        return None
    out = {"total": total, "healthy": value["healthy"]}
    for key in ("success_rate", "replan_rate",
                "escalation_rate", "human_checkpoint_rate"):
        rate = _eval_rate(value.get(key))
        if rate is None:
            return None
        out[key] = rate
    raw_avg = value.get("avg_score")
    if type(raw_avg) not in (int, float) or \
            not math.isfinite(float(raw_avg)) or \
            abs(float(raw_avg)) > _MAX_COUNT:
        return None
    out["avg_score"] = float(raw_avg)
    for key, decoded, keys in (
            ("outcomes", outcomes, ("code", "count")),
            ("feedback_types", feedback_types, ("code", "count")),
            ("top_failures", feedbacks, ("code", "count")),
            ("by_goal", goals, ("code", "total", "success",
                                "avg_score"))):
        rows = _eval_code_rows(value.get(key), decoded, keys)
        if rows is None:
            return None
        out[key] = rows
    if sum(r["count"] for r in out["outcomes"]) != total:
        return None
    if sum(r["count"] for r in out["feedback_types"]) != total:
        return None
    if sum(r["total"] for r in out["by_goal"]) != total:
        return None
    if any(r["success"] > r["total"] for r in out["by_goal"]):
        return None
    if any(r["count"] > total for r in out["top_failures"]):
        return None
    return out
