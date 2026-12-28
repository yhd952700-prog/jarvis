"""FX exchange shape judgement sole authority
(exchange-check 2026-12-27).

Residual exchange surfaces took tampered shapes straight
through: a bidi/control/surrogate or huge-padded snapshot
source counted as provenance, the money-time contract
crashed on an unhashable method and on non-mapping
response/error/outcome shapes, echoed secret method /
error / exception text, stringified a container space into
the IPC envelope, and let secret extra params ride IPC.
Garbage now fails closed: only a bounded plain-text source
counts as provenance and only judged envelope/params cross;
nothing echoes. Envelope judgement delegates
``failure_value`` (secret check delegates ``session_value``);
conversion judgement itself stays in the TS money-time
core -- this never becomes a second decision path.
exchange-sweep (same-currency rate, rate band, max_age)
and money-check (exact snapshot/money, verdict
reconciliation) are not redone.
"""
from __future__ import annotations

import unicodedata
from typing import Any, Optional

from src.common.session_value import secret_shaped_text

__all__ = [
    "exchange_error_parts",
    "fx_source_ok",
    "judged_exchange_method",
    "judged_exchange_params",
    "judged_exchange_space",
]

# Typed-fact keys the TS money-time core reads; anything
# else (a secret note, an api_key) never rides IPC.
_FACT_KEYS = frozenset({
    "minor_is_int", "minor", "currency",
    "state", "epoch_us",
    "has_tz", "zone_known", "local_text", "zone_name",
    "from_currency", "to_currency",
    "snapshot_from", "snapshot_to", "has_source",
    "as_of_state", "as_of_us", "now_state", "now_us",
    "max_age_seconds", "rate_parse_ok", "rate",
    "space_id", "money_time_space_id",
})

_UNSAFE_CATEGORIES = frozenset({"Cc", "Cf", "Cs", "Zl", "Zp"})


def _unsafe_text(value: str) -> bool:
    return any(unicodedata.category(ch) in _UNSAFE_CATEGORIES
               for ch in value)


def fx_source_ok(value: Any) -> bool:
    """Bounded plain-text provenance only.

    Raw length is judged before any strip/scan, so a
    huge whitespace pad never rides; bidi/control/
    surrogate text is not a source name.
    """
    if type(value) is not str or not 0 < len(value) <= 256:
        return False
    if not value.strip() or _unsafe_text(value):
        return False
    return not secret_shaped_text(value)


def judged_exchange_space(value: Any) -> Optional[str]:
    """Bounded single-token envelope Space; garbage None.

    A secret-shaped space never rides the envelope; a real
    Space id is never secret-shaped.
    """
    from src.common.failure_value import failure_space_or_none

    space = failure_space_or_none(value)
    if space is None or secret_shaped_text(space):
        return None
    return space


def judged_exchange_method(value: Any, methods: Any) -> Optional[str]:
    from src.common.failure_value import failure_method_or_none

    return failure_method_or_none(value, methods)


def judged_exchange_params(value: Any) -> Optional[dict]:
    """Typed-fact params only; garbage reads None.

    Container shape delegates ``failure_params_or_none``
    (stored-value reads, secret-named keys dropped); only
    known fact keys survive, and a fact value is a bool, a
    bounded int, None, or bounded plain non-secret text --
    a secret/huge/control text value neutralises to ""
    so the TS core refuses typed instead of the value
    riding or truncating into a verdict; a non-scalar
    value fails the whole params closed.
    """
    from src.common.failure_value import failure_params_or_none

    if value is None:
        return {}
    cleaned = failure_params_or_none(value)
    if cleaned is None:
        return None
    out = {}
    for key, item in cleaned.items():
        if key not in _FACT_KEYS:
            continue
        if item is None or type(item) is bool:
            out[key] = item
        elif type(item) is int:
            if abs(item) > 10 ** 18:
                return None
            out[key] = item
        elif type(item) is str:
            if len(item) > 256 or _unsafe_text(item) \
                    or secret_shaped_text(item):
                out[key] = ""
            else:
                out[key] = item
        else:
            return None
    return out


def exchange_error_parts(error: Any) -> dict:
    """Judged error parts; neutral message carries the label."""
    from src.common.failure_value import failure_error_parts

    parts = failure_error_parts(error)
    # Bounded text is not clean text: a secret-shaped
    # name/message/reason never rides the raised error.
    if secret_shaped_text(parts["name"]):
        parts["name"] = "Error"
    if secret_shaped_text(parts["message"]) \
            or parts["message"] == "model failure core refused":
        parts["message"] = "money time core refused"
    if parts["reason"] and secret_shaped_text(parts["reason"]):
        parts["reason"] = None
    return parts
