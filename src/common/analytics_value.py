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

Residual (analytics-check-b): secret/bidi/surrogate text and
evil str subclasses (strip/lower forging model/space) rode,
garbage created_at grouped as a fake date, giant-int cost
crashed float(), and a tampered verdict that did not reconcile
(row total, unpriced, duplicates, totals vs daily sums, p95)
rode whole.  Labels are exact-str only here (the usage label
authority still trims/caps), created_at must carry a real
date, and the verdict must reconcile or read None.
"""
from __future__ import annotations

import datetime
import math
import unicodedata
from typing import Any, Optional

from src.common.session_value import secret_shaped_text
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


_UNSAFE_CATEGORIES = frozenset({"Cc", "Cf", "Cs", "Zl", "Zp"})


def _unsafe(value: str) -> bool:
    return any(unicodedata.category(ch) in _UNSAFE_CATEGORIES
               for ch in value) or secret_shaped_text(value)


def _exact_text(value: Any, cap: int) -> Optional[str]:
    if type(value) is not str or len(value) > cap:
        return None
    if _unsafe(value):
        return None
    return value


def _label(value: Any, cap: int) -> Optional[str]:
    # Exact str only: an evil subclass strip()/lower() forged
    # the model/actor identity the label authority returned.
    if value is not None and type(value) is not str:
        return None
    label = usage_label_or_none(value, cap)
    if label is None or _unsafe(label):
        return None
    return label


def _space(value: Any) -> Optional[str]:
    if value is not None and type(value) is not str:
        return None
    space = usage_space_or_none(value)
    if space is None or _unsafe(space):
        return None
    return space


def _valid_date(text: str) -> bool:
    if len(text) != 10 or text[4] != "-" or text[7] != "-":
        return False
    if not (text[:4].isdigit() and text[5:7].isdigit()
            and text[8:].isdigit()):
        return False
    try:
        day = datetime.date(int(text[:4]), int(text[5:7]),
                            int(text[8:]))
    except ValueError:
        return False
    return 1970 <= day.year <= 2100


def _created(value: Any) -> str:
    text = _exact_text(value, _CREATED_CHARS)
    if not text or not _valid_date(text[:10]):
        return ""
    if len(text) > 10 and text[10] not in ("T", " "):
        return ""
    return text


def analytics_error_name(exc: BaseException) -> str:
    """Exception class name safe to echo, else neutral.

    A secret-shaped/overlong class name (or a metaclass hook
    returning one) never rides into reason/log text.
    """
    try:
        name = type(exc).__name__
    except Exception:  # noqa: BLE001 - hook must not crash face
        return "Error"
    if type(name) is not str or not name or len(name) > 128 \
            or secret_shaped_text(name):
        return "Error"
    if all(part.isidentifier() and len(part) <= 32
           for part in name.split(".")):
        return name
    return "Error"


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
    return _space(value)


def analytics_space_ok(value: Any) -> bool:
    # Blank/global is not a Space filter: it used to select
    # the legacy '' bucket as if it were a real Space report.
    return value is None or bool(_space(value))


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
    if type(value) is int and not 0 <= value <= MAX_ANALYTICS_COST:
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
        created = _created(row.get("created_at"))
        model = _label(row.get("model"),
                       MAX_USAGE_MODEL_CHARS) or ""
        actor = _label(row.get("actor"),
                       MAX_USAGE_ID_CHARS) or ""
        space = _space(row.get("space_id")) or ""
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


def _p95(value: Any) -> Optional[float]:
    # Per-call tokens: in+out, each capped at MAX_STORED_TOKENS.
    if type(value) not in (int, float):
        return None
    cap = 2 * MAX_STORED_TOKENS
    if type(value) is int and not 0 <= value <= cap:
        return None
    number = float(value)
    if not math.isfinite(number) or not 0 <= number <= cap:
        return None
    return number


def analytics_result_or_none(totals: Any, daily: Any) -> Optional[dict]:
    """Judge duckdb aggregate output before it rides out.

    A tampered/fake engine result (container counts, negative
    or NaN money, secret-bearing model, unbounded daily rows)
    reads None so the caller reports unavailable, never echoes.
    The verdict must also reconcile: each daily row total is
    in+out, unpriced never exceeds calls, (date, model) never
    repeats, daily sums equal the totals, and p95 never
    exceeds the token total (absent only when calls is 0).
    """
    if type(totals) not in (list, tuple) or len(totals) != 5:
        return None
    calls = _count(totals[0])
    total_tokens = _count(totals[1])
    cost_known = _cost(totals[2])
    unpriced = _count(totals[3])
    p95_raw = totals[4]
    p95 = None if p95_raw is None else _p95(p95_raw)
    if None in (calls, total_tokens, cost_known, unpriced) \
            or (p95_raw is not None and p95 is None):
        return None
    if unpriced > calls:
        return None
    if calls == 0:
        if total_tokens or cost_known or unpriced \
                or p95 is not None:
            return None
    elif p95 is None or p95 > total_tokens:
        return None
    if type(daily) not in (list, tuple) \
            or len(daily) > MAX_ANALYTICS_DAILY:
        return None
    if bool(daily) != bool(calls):
        return None
    rows = []
    seen = set()
    sum_calls = sum_tokens = sum_unpriced = 0
    sum_cost = 0.0
    for entry in daily:
        if type(entry) not in (list, tuple) or len(entry) != 8:
            return None
        date = _exact_text(entry[0], _CREATED_CHARS)
        model = _label(entry[1], MAX_USAGE_MODEL_CHARS)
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
        if date and not _valid_date(date):
            return None
        if row_calls < 1 or row_unpriced > row_calls \
                or row_total != row_in + row_out:
            return None
        # SUM(cost) is NULL only when every row is unpriced.
        if (row_cost is None) != (row_unpriced == row_calls):
            return None
        key = (date, model)
        if key in seen:
            return None
        seen.add(key)
        sum_calls += row_calls
        sum_tokens += row_total
        sum_unpriced += row_unpriced
        sum_cost += row_cost or 0.0
        rows.append({
            "date": date, "model": model, "calls": row_calls,
            "tokens_in": row_in, "tokens_out": row_out,
            "total_tokens": row_total,
            "cost_known_part": (None if row_cost is None
                                else round(row_cost, 6)),
            "cost_complete": row_unpriced == 0,
        })
    if sum_calls != calls or sum_tokens != total_tokens \
            or sum_unpriced != unpriced \
            or not math.isclose(sum_cost, cost_known,
                                rel_tol=1e-9, abs_tol=1e-6):
        return None
    return {
        "calls": calls,
        "total_tokens": total_tokens,
        "cost_known_part": round(cost_known, 6),
        "cost_complete": unpriced == 0,
        "p95_total_tokens": p95,
        "daily_by_model": rows,
    }
