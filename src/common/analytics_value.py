"""Analytics shape judgement (analytics-check 2026-12-27).

Single authority for the duckdb usage-analytics faces in
``analytics_query``.  The old input face str()-ified whatever
arrived: container created_at/model/actor/space landed as repr
(secret riding into the analytics table and back out in daily
rows), ``tokens_in=True`` counted 1, negative tokens subtracted
from totals, string/float tokens were coerced/truncated, huge
tokens overflowed, NaN/negative/string cost poisoned sums, a
container ``space_id`` filter and duckdb ``__version__`` echoed
as repr, bare-string rows crashed with the exception text in
the failure reason, and row count was unbounded.

Label/space caps delegate to the existing usage authority
(``usage_value``); this module only names the analytics row
shape, token/cost cleaning and result judgement.  Stored
garbage is cleaned on read (non-dict rows skipped, garbage
fields read empty/0/unpriced), never str()-ified; a garbage
container or space filter refuses fail-closed.
"""
from __future__ import annotations

import math
import unicodedata
from typing import Any, Optional

from src.common.usage_value import (
    MAX_STORED_TOKENS,
    MAX_SUMMARY_EVENTS,
    MAX_SUMMARY_ROWS,
    MAX_USAGE_ID_CHARS,
    MAX_USAGE_MODEL_CHARS,
    usage_label_or_none,
    usage_space_or_none,
)

MAX_ANALYTICS_ROWS = MAX_SUMMARY_EVENTS
MAX_ANALYTICS_DAILY = MAX_SUMMARY_ROWS
MAX_ANALYTICS_COST = 1e12
_CREATED_CHARS = 64
_VERSION_CHARS = 64


def _exact_text(value: Any, cap: int) -> Optional[str]:
    if type(value) is not str or len(value) > cap:
        return None
    if any(unicodedata.category(ch) == "Cc" for ch in value):
        return None
    return value


def analytics_version(value: Any) -> str:
    """Engine version text: exact bounded str, else empty."""
    return _exact_text(value, _VERSION_CHARS) or ""


def analytics_space_or_none(value: Any) -> Optional[str]:
    """Space filter: None (all) or a judged space id.

    Garbage reads None only when the caller passed None; the
    sentinel for refusal is handled by ``analytics_space_ok``.
    """
    if value is None:
        return None
    return usage_space_or_none(value)


def analytics_space_ok(value: Any) -> bool:
    return value is None or usage_space_or_none(value) is not None


def _tokens(value: Any) -> int:
    if type(value) is int:
        return value if 0 <= value <= MAX_STORED_TOKENS else 0
    if type(value) is float and math.isfinite(value) \
            and value.is_integer() \
            and 0 <= value <= MAX_STORED_TOKENS:
        return int(value)
    return 0


def _cost(value: Any) -> Optional[float]:
    if type(value) not in (int, float):
        return None
    number = float(value)
    if not math.isfinite(number) \
            or not 0 <= number <= MAX_ANALYTICS_COST:
        return None
    return number


def analytics_rows_or_none(rows: Any) -> Optional[list]:
    """Judged insert tuples, or None to refuse fail-closed.

    Exact list/tuple only (bare string/dict/None refuse, never
    iterated per character/key), capped at the summary event
    bound the caller already enforces.  Non-dict rows are
    skipped; garbage fields clean to empty/0/unpriced.
    """
    if type(rows) not in (list, tuple) \
            or len(rows) > MAX_ANALYTICS_ROWS:
        return None
    out = []
    for row in rows:
        if type(row) is not dict:
            continue
        created = _exact_text(row.get("created_at"),
                              _CREATED_CHARS) or ""
        model = usage_label_or_none(
            row.get("model"), MAX_USAGE_MODEL_CHARS) or ""
        actor = usage_label_or_none(
            row.get("actor"), MAX_USAGE_ID_CHARS) or ""
        space = usage_space_or_none(row.get("space_id")) or ""
        out.append((created, model, actor, space,
                    _tokens(row.get("tokens_in")),
                    _tokens(row.get("tokens_out")),
                    _cost(row.get("cost"))))
    return out


def _count(value: Any) -> Optional[int]:
    if type(value) is int:
        return value if 0 <= value <= 10 ** 15 else None
    if type(value) is float and math.isfinite(value) \
            and value.is_integer() and 0 <= value <= 10 ** 15:
        return int(value)
    return None


def analytics_result_or_none(totals: Any, daily: Any) -> Optional[dict]:
    """Judge duckdb aggregate output before it rides out.

    A tampered/fake engine result (container counts, negative
    or NaN money, secret-bearing model, unbounded daily rows)
    reads None so the caller reports unavailable, never echoes.
    """
    if type(totals) not in (list, tuple) or len(totals) != 5:
        return None
    calls = _count(totals[0])
    total_tokens = _count(totals[1])
    cost_known = _cost(totals[2])
    unpriced = _count(totals[3])
    p95_raw = totals[4]
    p95 = None if p95_raw is None else _cost(p95_raw)
    if None in (calls, total_tokens, cost_known, unpriced) \
            or (p95_raw is not None and p95 is None):
        return None
    if type(daily) not in (list, tuple) \
            or len(daily) > MAX_ANALYTICS_DAILY:
        return None
    rows = []
    for entry in daily:
        if type(entry) not in (list, tuple) or len(entry) != 8:
            return None
        date = _exact_text(entry[0], _CREATED_CHARS)
        model = usage_label_or_none(entry[1],
                                    MAX_USAGE_MODEL_CHARS)
        row_calls = _count(entry[2])
        row_in = _count(entry[3])
        row_out = _count(entry[4])
        row_total = _count(entry[5])
        row_cost = None if entry[6] is None else _cost(entry[6])
        row_unpriced = _count(entry[7])
        if None in (date, model, row_calls, row_in, row_out,
                    row_total, row_unpriced) \
                or (entry[6] is not None and row_cost is None):
            return None
        rows.append({
            "date": date, "model": model, "calls": row_calls,
            "tokens_in": row_in, "tokens_out": row_out,
            "total_tokens": row_total,
            "cost_known_part": (None if row_cost is None
                                else round(row_cost, 6)),
            "cost_complete": row_unpriced == 0,
        })
    return {
        "calls": calls,
        "total_tokens": total_tokens,
        "cost_known_part": round(cost_known, 6),
        "cost_complete": unpriced == 0,
        "p95_total_tokens": p95,
        "daily_by_model": rows,
    }
