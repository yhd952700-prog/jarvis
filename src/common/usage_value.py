"""Usage-ledger shape judgement (usage-ledger check 2026-12-26).

Single authority for the account usage ledger's label/id-set/
stored-row faces.  The old write face str()-ified whatever
arrived: a list model/session/key/space landed as its repr, a
100k route grade landed whole, ``estimated="false"`` read as
estimated, and cache tokens could exceed total input (the
meter clamps each cache leg separately, so read+write could
still exceed).  Read faces iterated a bare-string ``owners``
per character -- ``owners="alice"`` matched account ``"a"``
and hid alice's own rows -- and a stored text/blob token row
crashed every summary/events read.

Token-count range judgement stays with the existing token
authority (``limit_value.token_limit_or_none``, 1e12 ceiling);
this module only names the ledger's label caps, id-set shape,
cache invariant and stored-row cleaning.  Invalid writes read
None so the caller refuses fail-closed; stored garbage is
cleaned on read, never str()-ified into the record and never
allowed to poison totals.

Numeric verdicts (cache_within_input/usage_days/
stored_tokens/stored_estimated) live in the TS core
``usage.value`` (sidecar/src/usage-value-judgement.ts,
dual346 A); this module keeps probes only (kind plus
int/float repr, string codepoints). Label/id-set/text
shape stays local. Core unavailable: cache legs read
(0, 0), days read None, stored reads 0, estimated
reads False, fail closed. Former Python numeric
verdicts deleted.
"""
from __future__ import annotations

import unicodedata
from typing import Any, Optional

MAX_USAGE_MODEL_CHARS = 200
MAX_USAGE_ID_CHARS = 512
MAX_USAGE_SPACE_CHARS = 128
MAX_USAGE_ROUTE_CHARS = 64
MAX_USAGE_REASONING_CHARS = 200
#: Id-set bound for IN (...) faces (SQLite variables).
MAX_USAGE_IDS = 10000
#: Stored token ceiling, same bound as the write authority.
MAX_STORED_TOKENS = 1_000_000_000_000
#: Key-usage window ceiling (100 years); beyond is garbage,
#: not a window -- timedelta overflow crashed the face.
MAX_USAGE_DAYS = 36500

_SPOOF_FORMAT = frozenset(
    "\u200b\u200e\u200f\u061c\ufeff"
    "\u202a\u202b\u202c\u202d\u202e"
    "\u2066\u2067\u2068\u2069")


def _fact(value: Any) -> dict:
    """Probe: kind + int/float repr / codepoints.

    Bool carries its truth as int 1/0 so the core
    can tell stored True from stored False."""
    if value is None:
        return {"kind": "none", "int": None,
                "float": None, "text": None}
    if isinstance(value, bool):
        return {"kind": "bool",
                "int": "1" if value else "0",
                "float": None, "text": None}
    if isinstance(value, int):
        text = str(value)
        int_fact = text if len(text.lstrip("-")) <= 19 else (
            "overflow_neg" if value < 0 else "overflow_pos")
        try:
            float_fact = repr(float(value))
        except OverflowError:
            float_fact = "overflow"
        return {"kind": "int", "int": int_fact,
                "float": float_fact, "text": None}
    if isinstance(value, float):
        return {"kind": "float", "int": None,
                "float": repr(value), "text": None}
    if isinstance(value, str):
        stripped = value.strip()
        points = [ord(ch) for ch in stripped] \
            if len(stripped) <= 1024 else None
        return {"kind": "str", "int": None,
                "float": None, "text": points}
    return {"kind": "invalid", "int": None,
            "float": None, "text": None}


def _judge(method: str, params: dict):
    from src.dual_engine.usage_value_judgement import judge

    try:
        verdict = judge(method, "global_legacy", params)
    except Exception:
        return None
    if not isinstance(verdict, dict) \
            or verdict.get("ok") is not True:
        return None
    raw = verdict.get("value")
    return raw if isinstance(raw, str) else None


def usage_label_or_none(value: Any, cap: int) -> Optional[str]:
    """Optional single-line label: None/blank reads empty.

    Non-strings and overlong/control-bearing text read None
    (refuse), never a repr in the ledger.
    """
    if value is None:
        return ""
    if not isinstance(value, str):
        return None
    trimmed = unicodedata.normalize("NFC", value.strip())
    if len(trimmed) > cap:
        return None
    if any(unicodedata.category(ch) == "Cc"
           or ch in _SPOOF_FORMAT for ch in trimmed):
        return None
    return trimmed


def usage_space_or_none(value: Any) -> Optional[str]:
    """Space attribution: blank/global reads legacy empty.

    ``global`` (any case) is not a Space id; it used to land
    as a fake Space of its own, invisible to both the legacy
    claim window and any real Space filter.
    """
    space = usage_label_or_none(value, MAX_USAGE_SPACE_CHARS)
    if space is None:
        return None
    return "" if space.lower() == "global" else space


def usage_id_set_or_none(value: Any) -> Optional[list]:
    """Id set for owners/visible-space faces.

    None stays None (unfiltered).  A bare string is ONE id --
    iterating it per character let ``owners="alice"`` match
    account ``"a"``.  Non-string entries drop fail-closed; an
    unrecognised container reads as the empty set (matches
    nothing), never as unfiltered.
    """
    if value is None:
        return None
    if isinstance(value, str):
        return [value]
    if isinstance(value, (list, tuple, set, frozenset)):
        ids = [item for item in value if isinstance(item, str)]
        return ids[:MAX_USAGE_IDS]
    return []


def cache_within_input(tokens_in: int, cache_read: int,
                       cache_write: int) -> tuple:
    """Cache legs clamped so read+write never exceeds input.

    ``tokens_in`` is total input including cache (meter
    口径); uncached = in - read - write must not go negative
    and bill as a negative leg. Judgement in the TS core;
    core unavailable reads (0, 0), fail closed."""
    raw = _judge("cache_within_input", {
        "tokens_in": _fact(tokens_in),
        "cache_read": _fact(cache_read),
        "cache_write": _fact(cache_write)})
    if raw is None:
        return 0, 0
    read, _, write = raw.partition(",")
    return int(read), int(write)


def usage_days_or_none(value: Any) -> Optional[int]:
    """Key-usage window days: integral in [0, MAX], else None.

    Huge windows clamp to the ceiling (all-time intent),
    never timedelta-overflow; negative/garbage refuse.
    Judgement in the TS core; core unavailable reads
    None, fail closed."""
    raw = _judge("usage_days", {"value": _fact(value)})
    return None if raw is None else int(raw)


def stored_tokens(value: Any) -> int:
    """Stored token count cleaned: garbage reads 0, clamped.

    Text/blob rows crashed ``int()`` on every read; negative
    rows subtracted from totals; huge rows overflowed SQL
    SUM.  Only true numbers count, truncated toward zero.
    Judgement in the TS core; core unavailable reads 0."""
    raw = _judge("stored_tokens", {"value": _fact(value)})
    return 0 if raw is None else int(raw)


def stored_usage_text(value: Any) -> str:
    """Stored label cleaned: non-string reads empty.

    Blob model/actor read back as ``"b'alice'"`` repr buckets;
    control characters are flattened so a stored newline
    cannot forge a line in exports/logs.
    """
    if not isinstance(value, str):
        return ""
    cleaned = "".join(
        " " if unicodedata.category(ch) == "Cc"
        or ch in _SPOOF_FORMAT else ch
        for ch in value)
    return " ".join(cleaned.split())


def stored_estimated(value: Any) -> bool:
    """Only the canonical stored 1 reads estimated.

    ``estimated="false"`` (text affinity) bool()-read as True,
    marking a real-usage row as an estimate. Judgement in
    the TS core; core unavailable reads False."""
    raw = _judge("stored_estimated", {"value": _fact(value)})
    return raw == "1"


# --- Billing usage residual (usage-check 2026-12-27) ---
# Price table / model identity / aggregate shapes for
# BillingEngine: a list price table, container model key or
# secret-bearing price entry used to land whole; a tampered
# aggregate crashed usage_report; the usage_report verdict
# was trusted raw ("false" read unknown, string costs and
# out-of-range unknown indices rode into the report).
import math as _math

MAX_PRICE_MODELS = 10000
MAX_PRICE_VALUE = 1e12
_PRICE_FIELDS = ("input", "output", "cached_input", "cache_write")
_AGG_FIELDS = ("tokens_in", "tokens_out", "tokens_cache_read",
               "tokens_cache_write", "total_tokens", "cost",
               "unknown")


def _price_number(value: Any) -> Optional[float]:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    number = float(value)
    if not _math.isfinite(number) or number < 0 \
            or number > MAX_PRICE_VALUE:
        return None
    return number


def price_table_or_none(value: Any) -> Optional[dict]:
    """Cleaned deep copy of a price table, else None.

    Model keys are bounded single-line labels; entries are a
    finite non-negative number or a dict of only the four
    price fields (a secret key beside them refuses whole).
    """
    if not isinstance(value, dict) or len(value) > MAX_PRICE_MODELS:
        return None
    table: dict = {}
    for model, entry in value.items():
        name = usage_label_or_none(model, MAX_USAGE_MODEL_CHARS)
        if not name:
            return None
        if isinstance(entry, dict):
            if not entry or any(k not in _PRICE_FIELDS for k in entry):
                return None
            cleaned = {}
            for field, raw in entry.items():
                number = _price_number(raw)
                if number is None:
                    return None
                cleaned[field] = number
            table[name] = cleaned
        else:
            number = _price_number(entry)
            if number is None:
                return None
            table[name] = number
    return table


def usage_model_or_none(value: Any) -> Optional[str]:
    """Billing model identity: bounded single-line, else None."""
    name = usage_label_or_none(value, MAX_USAGE_MODEL_CHARS)
    return name or None


def usage_aggregates_or_none(value: Any) -> Optional[list]:
    """Tampered aggregate table judged: [(model, agg copy)].

    Every field must be a finite non-negative number (unknown
    only 0/1); garbage reads None so the report fails closed
    instead of crashing or riding a repr into totals.
    """
    if not isinstance(value, dict) or len(value) > MAX_PRICE_MODELS:
        return None
    rows = []
    for model, agg in value.items():
        name = usage_model_or_none(model)
        if name is None or not isinstance(agg, dict):
            return None
        cleaned = {}
        for field in _AGG_FIELDS:
            number = _price_number(agg.get(field, 0.0))
            if number is None:
                return None
            if field == "unknown" and number not in (0.0, 1.0):
                return None
            cleaned[field] = number
        rows.append((name, cleaned))
    return rows


# --- Usage report refill (usage-check-b 2026-12-27) ---
# judge_report trusted the verdict raw: container calls rode
# secret into the report, "false" read cost_complete, negative
# day/model indices wrapped to the last entry, numeric NaN
# costs and 9999 shares rode, container trend/days rode, and
# bare-string events / container created_at crashed or
# str()-ified. Only the TS core's real shapes refill now;
# counts/tokens/money delegate to spend_value, no copy.
_REPORT_ERRORS = ("ValueError", "TypeError", "OverflowError",
                  "ZeroDivisionError", "ForecastError")
_REPORT_TRENDS = ("stable", "increasing", "decreasing")


def usage_report_rows_or_none(value: Any) -> Optional[list]:
    if type(value) not in (list, tuple) or len(value) > 1000000:
        return None
    if any(type(row) is not dict for row in value):
        return None
    return list(value)


def usage_report_text_or_none(value: Any) -> Optional[str]:
    if type(value) is not str or len(value) > 64:
        return None
    if any(ord(c) < 0x20 or ord(c) == 0x7F for c in value):
        return None
    return value


def usage_report_days_or_none(value: Any) -> Optional[int]:
    if type(value) is not int or not 1 <= value <= MAX_USAGE_DAYS:
        return None
    return value


def _report_money(value: Any) -> Optional[float]:
    # TS sends canonical money strings; a numeric NaN is tamper.
    if type(value) is not str:
        return None
    from src.common.spend_value import spend_money_or_none
    return spend_money_or_none(value)


def _report_index(value: Any, size: int, seen: set) -> Optional[int]:
    from src.common.spend_value import spend_index_or_none
    return spend_index_or_none(value, size, seen)


def _report_agg(value: Any, size: int) -> Optional[dict]:
    from src.common.spend_value import (
        spend_count_or_none, spend_tokens_or_none)
    if type(value) is not dict:
        return None
    calls = spend_count_or_none(value.get("calls"))
    tokens = spend_tokens_or_none(value.get("total_tokens"))
    known = _report_money(value.get("cost_known_part"))
    complete = value.get("cost_complete")
    status = value.get("pricing_status")
    unknown_raw = value.get("unknown_models")
    if None in (calls, tokens, known) or type(complete) is not bool \
            or status not in ("priced", "unknown_price") \
            or complete is not (status == "priced") \
            or type(unknown_raw) is not list \
            or len(unknown_raw) > 10000:
        return None
    seen: set = set()
    unknown = []
    for item in unknown_raw:
        index = _report_index(item, size, seen)
        if index is None:
            return None
        unknown.append(index)
    if complete is bool(unknown):
        return None
    if complete:
        cost = _report_money(value.get("cost"))
        if cost is None:
            return None
    else:
        if value.get("cost") is not None:
            return None
        cost = None
    return {"calls": calls, "total_tokens": tokens, "cost": cost,
            "cost_known_part": known, "cost_complete": complete,
            "pricing_status": status, "unknown_models": unknown}


def _report_share(value: Any) -> Optional[float]:
    share = _report_money(value)
    if share is None or not 0 <= share <= 100:
        return None
    return share


def _report_alloc(value: Any, key: str, size: int) -> Optional[list]:
    if type(value) is not list or len(value) > 10000:
        return None
    seen: set = set()
    out = []
    for row in value:
        if type(row) is not dict:
            return None
        index = _report_index(row.get(key), size, seen)
        known = _report_money(row.get("cost_known_part"))
        raw_share = row.get("share_pct")
        share = None if raw_share is None else _report_share(raw_share)
        if index is None or known is None \
                or (raw_share is not None and share is None):
            return None
        out.append({key: index, "cost_known_part": known,
                    "share_pct": share})
    return out


def _report_buckets(value: Any, key: str, size: int,
                    names: int) -> Optional[list]:
    if type(value) is not list or len(value) > 10000:
        return None
    seen: set = set()
    out = []
    for row in value:
        if type(row) is not dict:
            return None
        index = _report_index(row.get(key), size, seen)
        agg = _report_agg(row, names)
        if index is None or agg is None:
            return None
        out.append({key: index, **agg})
    return out


def usage_report_error_or_none(value: Any) -> Optional[tuple]:
    """(error, message) for a judged error verdict, (None, None)
    for no error, None for garbage. Unknown errors and raw
    messages never echo; known conversion prefixes keep."""
    if type(value) is not dict:
        return None
    error = value.get("error")
    if error is None:
        return (None, None)
    if error not in _REPORT_ERRORS:
        return None
    message = value.get("message")
    if type(message) is not str or len(message) > 512 \
            or any(ord(c) < 0x20 or ord(c) == 0x7F for c in message):
        message = ""
    if error != "ForecastError" and not message.startswith((
            "invalid literal for int()",
            "int() argument must be",
            "could not convert string to float")):
        message = ""
    return (error, message)


def usage_report_verdict_or_none(value: Any, *, names: int,
                                 prev_names: int, days: int,
                                 months: int,
                                 empty: bool) -> Optional[dict]:
    from src.common.spend_value import (
        spend_count_or_none, spend_tokens_or_none)
    if type(value) is not dict:
        return None
    current = _report_agg(value.get("current"), names)
    previous = _report_agg(value.get("previous"), prev_names)
    daily = _report_buckets(value.get("daily"), "day_code",
                            days, names)
    monthly = _report_buckets(value.get("monthly"), "month_code",
                              months, names)
    by_bot = _report_alloc(value.get("allocation_by_bot"),
                           "bot", names)
    by_model = _report_alloc(value.get("allocation_by_model"),
                             "model", names)
    compare_raw = value.get("compare")
    if None in (current, previous, daily, monthly, by_bot,
                by_model) or type(compare_raw) is not dict:
        return None
    calls_delta = compare_raw.get("calls_delta")
    if type(calls_delta) is not int \
            or abs(calls_delta) > 10 ** 15:
        return None
    tokens_delta = spend_tokens_or_none(
        compare_raw.get("tokens_delta"))
    cost_delta = _report_money(compare_raw.get("cost_known_delta"))
    active = spend_count_or_none(value.get("active_days"))
    avg = _report_money(value.get("forecast_daily_avg"))
    nxt = _report_money(value.get("forecast_next_30d"))
    trend = value.get("forecast_trend")
    confidence = value.get("forecast_confidence")
    tip_unknown = value.get("tip_unknown")
    tip_empty = value.get("tip_empty")
    tip_model = value.get("tip_top_model")
    tip_share_raw = value.get("tip_top_share_pct")
    if None in (tokens_delta, cost_delta, active, avg, nxt) \
            or active != max(1, len(daily)) \
            or trend not in _REPORT_TRENDS \
            or type(confidence) not in (int, float) \
            or not 0 <= confidence <= 1 \
            or type(tip_unknown) is not bool \
            or tip_unknown is not bool(current["unknown_models"]) \
            or type(tip_empty) is not bool \
            or tip_empty is not empty:
        return None
    if tip_model is None:
        if tip_share_raw is not None:
            return None
        tip_share = None
    else:
        tip_model = _report_index(tip_model, names, set())
        tip_share = _report_share(tip_share_raw)
        if tip_model is None or tip_share is None \
                or tip_share < 50:
            return None
    return {
        "current": current, "previous": previous, "daily": daily,
        "monthly": monthly, "allocation_by_bot": by_bot,
        "allocation_by_model": by_model,
        "compare": {"calls_delta": calls_delta,
                    "tokens_delta": tokens_delta,
                    "cost_known_delta": cost_delta},
        "active_days": active, "forecast_daily_avg": avg,
        "forecast_next_30d": nxt, "forecast_trend": trend,
        "forecast_confidence": float(confidence),
        "tip_unknown": tip_unknown, "tip_empty": tip_empty,
        "tip_top_model": tip_model,
        "tip_top_share_pct": tip_share}
