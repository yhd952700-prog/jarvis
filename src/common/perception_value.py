"""Perception residual shape judgement sole authority
(perception-check).

vision-check judged perception inputs/records; the residual
surfaces were the TS verdict shape (garbage verdicts crashed
with KeyError/TypeError or rode in as a bogus state), the
dual-engine contract envelope (non-mapping responses crashed
AttributeError, reprs rode into errors), WorldModel growth
(entities unbounded, events aliased, last_seen regressed),
Observation timestamps (naive/future rode in) and the gateway
multimodal HTTP surface (modality case rejected unlike every
other surface, unbounded note, unbounded error echo).
Judgement itself stays with the TS core; this module only
judges shapes.  Confidence delegates to ``vision_value``,
single-line text to ``policy_value`` -- no second copy.
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any, Optional

from src.common.policy_value import single_line_text
from src.common.vision_value import confidence_or_zero

STATES = frozenset({
    "NEW", "UNDERSTOOD", "EMPTY", "NOT_IMPLEMENTED",
    "ENGINE_UNAVAILABLE",
})
MAX_NOTE_CHARS = 100_000
_FUTURE_SKEW = timedelta(days=1)


def state_or_new(value: Any) -> str:
    """Observation state vocabulary; garbage reads NEW."""
    if isinstance(value, str):
        text = value.strip().upper()
        if text in STATES:
            return text
    return "NEW"


def timestamp_or_now(value: Any) -> datetime:
    """Aware UTC timestamp; naive reads UTC, garbage/future now."""
    now = datetime.now(timezone.utc)
    if not isinstance(value, datetime):
        return now
    stamp = value if value.tzinfo is not None else value.replace(
        tzinfo=timezone.utc)
    try:
        stamp = stamp.astimezone(timezone.utc)
    except Exception:  # broken tzinfo hooks too (a27)
        return now  # extreme stamp reads garbage/now (a26)
    return now if stamp > now + _FUTURE_SKEW else stamp


def verdict_or_raise(value: Any, required: tuple) -> dict:
    """TS verdict shape: mapping with required keys, else raise.

    A garbage verdict is a contract failure -- fail closed,
    never fabricate an observation from it and never crash
    with a bare KeyError/TypeError.
    """
    if type(value) is not dict:
        raise ValueError("perception verdict is not an object")
    for key in required:
        if key not in value:
            raise ValueError(f"perception verdict missing {key}")
    return value


def verdict_state(value: Any, extra: frozenset = frozenset()) -> str:
    """Verdict state must be in vocabulary, else fail closed.

    ``extra`` carries method-specific states (combine PARTIAL
    is a combine verdict, never an Observation state)."""
    if isinstance(value, str):
        text = value.strip().upper()
        if text in STATES or text in extra:
            return text
    raise ValueError("perception verdict state unknown")


def verdict_confidence(value: Any) -> float:
    """Verdict confidence must be a real number in [0, 1]."""
    if type(value) not in (int, float):
        raise ValueError("perception verdict confidence not numeric")
    return confidence_or_zero(value)


def verdict_index(value: Any) -> Optional[int]:
    """Verdict entity index: strict int or None, bool never 1."""
    if value is None:
        return None
    if type(value) is not int:
        raise ValueError("perception verdict index not an integer")
    return value


def verdict_count(value: Any) -> int:
    """Verdict count: strict non-negative int, else fail closed."""
    if type(value) is not int or value < 0:
        raise ValueError("perception verdict count invalid")
    return value


def error_text(value: Any, cap: int = 200) -> str:
    """Bounded single-line error text; containers read empty."""
    return single_line_text(value, cap)
