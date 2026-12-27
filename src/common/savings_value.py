"""Savings judgement authority (savings-check 2026-12-27).

One place decides whether a savings figure may be shown.
Unknown/garbage savings is None (未知价) -- never NaN/inf
(a tampered verdict kind must not read as infinite savings),
never bool-as-1, never a container repr/crash. Numeric bounds
delegate to router_value.savings_or_none; token counts
delegate to cost_value.cost_tokens_or_none. No second copy.
"""
from __future__ import annotations

from typing import Any, Optional

from src.common.cost_value import cost_tokens_or_none
from src.common.router_value import savings_or_none


def judged_savings(value: Any) -> Optional[float]:
    """Finite bounded savings or None; garbage never raises.

    TS verdict numbers cross IPC as canonical decimal strings;
    only that shape (never nan/inf/hex/underscore) is parsed.
    """
    if isinstance(value, str):
        import re

        if len(value) > 64 or not re.fullmatch(
                r"-?\d+(\.\d+)?([eE][+-]?\d+)?", value):
            return None
        try:
            value = float(value)
        except ValueError:
            return None
    if value is None or type(value) not in (int, float):
        return None
    try:
        return savings_or_none(value)
    except (ValueError, OverflowError):
        return None


def savings_fact_or_none(fact: Any) -> Optional[float]:
    """Dual-engine savings fact read-back, fail closed.

    Only a plain dict with a finite bounded ``value`` reads as
    savings; kind nan/inf/-inf, containers, bools and strings
    read unknown. ``neg_zero`` counts only on true True.
    """
    if type(fact) is not dict:
        return None
    if fact.get("kind") in ("nan", "inf", "-inf"):
        return None
    if fact.get("neg_zero") is True:
        return -0.0
    value = fact.get("value")
    if type(value) not in (int, float):
        return None
    return judged_savings(value)


def tokens_saved_or_none(before: Any, after: Any) -> Optional[int]:
    """Compression token savings; both counts judged first."""
    judged_before = cost_tokens_or_none(before)
    judged_after = cost_tokens_or_none(after)
    if judged_before is None or judged_after is None:
        return None
    return judged_before - judged_after


def savings_tokens(value: Any) -> int:
    """Write-face token count for a savings estimate."""
    judged = cost_tokens_or_none(value)
    if judged is None:
        raise ValueError("invalid token counts")
    return judged
