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
