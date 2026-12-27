"""Spend (usage-spend) judgement shapes; sole authority.

spend-check 2026-12-27: the usage-spend dual-engine adapter
stringified a container space (secret fields included) into
the IPC envelope and let a huge space ride, crashed on an
unhashable method, echoed an unknown method, crashed on
bare-string params, let secret params ride, crashed or
echoed container repr on a non-mapping response/error,
echoed transport/sidecar exceptions raw, let a garbage
envelope reach the sidecar, crashed on a non-mapping
outcome, and decoded a tampered verdict raw (container
calls, "false" cost_complete, negative unpriced, container
error, out-of-range group index, evil pricing_status).
Judge inputs char-split a bare string, a container model /
assignee stringified (secret included) into the refill,
and conversion error messages carried the raw value.
Garbage now fails closed; envelope/params/error judgement
delegates to failure_value. Budget/economy/billing/
metering/usage/cost surfaces are not redone.
"""
from __future__ import annotations

import math
import re
from typing import Any, Optional

_MAX_COUNT = 10 ** 15
_MONEY_RE = re.compile(r"-?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?")
_TOKEN_RE = re.compile(r"-?\d{1,19}")

SPEND_ERROR_CLASSES = {
    "ValueError": ValueError,
    "TypeError": TypeError,
    "OverflowError": OverflowError,
    "AttributeError": AttributeError,
    "ZeroDivisionError": ZeroDivisionError,
    "IndexError": IndexError,
    "KeyError": KeyError,
}


def judged_spend_space(value):
    """Bounded single-token envelope Space; garbage reads None."""
    from src.common.failure_value import failure_space_or_none
    return failure_space_or_none(value)


def judged_spend_method(value, methods):
    from src.common.failure_value import failure_method_or_none
    return failure_method_or_none(value, methods)


def judged_spend_params(value):
    """Real mapping params, secret-named keys dropped; else None."""
    from src.common.failure_value import failure_params_or_none
    return failure_params_or_none(value)


def spend_error_parts(error, label: str) -> dict:
    """Judged error parts; neutral message carries the core label."""
    from src.common.failure_value import failure_error_parts
    parts = failure_error_parts(error)
    if parts["message"] == "model failure core refused":
        parts["message"] = f"{label} core refused"
    return parts


def spend_rows_or_raise(value: Any, name: str) -> Any:
    """Row sequence judgement: a bare string/dict/None/non-iterable
    is a neutral ValueError (never char/keys iteration); list,
    tuple and real iterators keep their legacy semantics."""
    if value is None or isinstance(value, (str, bytes, dict)):
        raise ValueError(f"{name} must be a sequence of row dicts")
    try:
        iter(value)
    except TypeError:
        raise ValueError(
            f"{name} must be a sequence of row dicts") from None
    return value


def judged_spend_key(value: Any) -> str:
    """Model/assignee/status/date key: bounded real text only,
    a container never stringifies into the refill."""
    if not isinstance(value, str) or len(value) > 512:
        return ""
    if any(ord(c) < 0x20 or ord(c) == 0x7F for c in value):
        return ""
    return value


def spend_error_fact_message(exc: BaseException) -> str:
    """Conversion refusal message without the raw value: the
    float()/int() messages embed the literal (secret included)."""
    text = str(exc)
    for prefix in ("could not convert string to float",
                   "invalid literal for int() with base 10",
                   "invalid literal for int()"):
        if text.startswith(prefix):
            return prefix
    return "conversion failed"


def _count(value: Any) -> Optional[int]:
    if isinstance(value, bool) or not isinstance(value, int):
        return None
    return value if 0 <= value <= _MAX_COUNT else None


def _tokens(value: Any) -> Optional[int]:
    if isinstance(value, str):
        if not _TOKEN_RE.fullmatch(value):
            return None
        value = int(value)
    if isinstance(value, bool) or not isinstance(value, int):
        return None
    return value if abs(value) <= _MAX_COUNT else None


def _money(value: Any) -> Optional[float]:
    """TS money string (decimal, or nan/inf/-inf) or real number."""
    if isinstance(value, str):
        if value in ("nan", "inf", "-inf"):
            return float(value)
        if not _MONEY_RE.fullmatch(value):
            return None
        return float(value)
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    try:
        return float(value)
    except OverflowError:
        return None


def spend_bucket_or_none(row: Any) -> Optional[dict]:
    """Decoded spend bucket, only the TS core's real shape:
    counts are real ints, tokens/money are canonical strings,
    cost_complete is a real bool consistent with unpriced."""
    if type(row) is not dict:
        return None
    calls = _count(row.get("calls"))
    tokens_in = _tokens(row.get("tokens_in"))
    tokens_out = _tokens(row.get("tokens_out"))
    known = _money(row.get("cost_known_part"))
    unpriced = _count(row.get("unpriced_rows"))
    complete = row.get("cost_complete")
    if None in (calls, tokens_in, tokens_out, known, unpriced) \
            or type(complete) is not bool or unpriced > calls \
            or complete is not (unpriced == 0):
        return None
    if complete:
        cost = _money(row.get("cost"))
        if cost is None or not _same_money(cost, known):
            return None
    else:
        if row.get("cost") is not None:
            return None
        cost = None
    return {
        "calls": calls, "tokens_in": tokens_in,
        "tokens_out": tokens_out, "cost_known_part": known,
        "cost": cost, "cost_complete": complete,
        "unpriced_rows": unpriced,
    }


def _same_money(a: float, b: float) -> bool:
    return a == b or (math.isnan(a) and math.isnan(b))


def spend_index_or_none(value: Any, size: int,
                        seen: set) -> Optional[int]:
    index = _count(value)
    if index is None or index >= size or index in seen:
        return None
    seen.add(index)
    return index


def spend_grouped_or_none(rows: Any, names: list) -> Optional[list]:
    """Grouped bucket rows with in-range unique indices."""
    if type(rows) is not list or len(rows) > 10000:
        return None
    seen: set = set()
    out = []
    for row in rows:
        if type(row) is not dict:
            return None
        index = spend_index_or_none(row.get("index"), len(names), seen)
        bucket = spend_bucket_or_none(row)
        if index is None or bucket is None:
            return None
        out.append((index, bucket))
    return out


def spend_model_rows_or_none(rows: Any, names: list) -> Optional[list]:
    grouped = spend_grouped_or_none(rows, names)
    if grouped is None:
        return None
    out = []
    for (index, bucket), row in zip(grouped, rows, strict=True):
        status = row.get("pricing_status")
        if status not in ("priced", "unknown_price") \
                or (status == "priced") is not bucket["cost_complete"]:
            return None
        share_raw = row.get("share_pct")
        share = None if share_raw is None else _money(share_raw)
        if share_raw is not None and share is None:
            return None
        out.append((index, bucket, share, status))
    return out


def spend_employee_rows_or_none(rows: Any,
                                names: list) -> Optional[list]:
    if type(rows) is not list or len(rows) > 10000:
        return None
    seen: set = set()
    out = []
    for row in rows:
        if type(row) is not dict:
            return None
        index = spend_index_or_none(row.get("index"), len(names), seen)
        counts = {key: _count(row.get(key)) for key in (
            "open", "running", "completed", "failed", "total_tasks",
            "usage_calls", "usage_unpriced_rows")}
        tokens = _tokens(row.get("usage_tokens"))
        known = _money(row.get("usage_cost_known_part"))
        if index is None or tokens is None or known is None \
                or any(v is None for v in counts.values()) \
                or counts["usage_unpriced_rows"] > counts["usage_calls"]:
            return None
        out.append((index, counts, tokens, known))
    return out


def raise_spend_verdict_error(verdict: Any) -> dict:
    """Judged verdict envelope: a real dict whose error is null
    or a known conversion class with a bounded message; a
    tampered verdict fails closed, nothing echoes."""
    if type(verdict) is not dict:
        raise RuntimeError("usage spend verdict malformed")
    error = verdict.get("error")
    if error is None:
        return verdict
    cls = SPEND_ERROR_CLASSES.get(error) \
        if isinstance(error, str) else None
    if cls is None:
        raise RuntimeError("usage spend verdict malformed")
    from src.common.failure_value import failure_text_or_empty
    message = failure_text_or_empty(verdict.get("message"))
    raise cls(message or f"usage spend failed: {error}")


def spend_count_or_none(value: Any) -> Optional[int]:
    return _count(value)


def spend_tokens_or_none(value: Any) -> Optional[int]:
    return _tokens(value)


def spend_money_or_none(value: Any) -> Optional[float]:
    return _money(value)
