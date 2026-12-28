"""Timeout judgement (timeout-check).

Residual timeout surfaces took caller/stored values straight into
``asyncio.wait_for`` / ``Popen.wait`` / ``Thread.join`` /
``Future.result``: garbage crashed (str/container), NaN/negative
read as instant timeout, inf/huge hung or overflowed and masked
the real result, bool read as 1 second, and a ``"false"`` retry
flag retried a timed-out shell command (double-run). This module
is the single authority: a usable timeout is a true finite
number in ``(0, high]``; anything else reads the caller's safe
default. Retry is allowed only for a true ``True``.
"""
from __future__ import annotations

from typing import Any

from .duration_value import judged_duration_number

__all__ = [
    "retry_allowed",
    "timeout_seconds_judged",
    "timeout_seconds_or_default",
    "timeout_seconds_or_none",
]

#: No single wait in Jarvis legitimately exceeds a day; beyond
#: that the value is malformed (and overflows platform timers).
MAX_TIMEOUT_SECONDS = 86400.0


def _judged_high(high: Any) -> float:
    # duration-check 2026-12-28: inf/NaN/garbage high widened
    # the wait ceiling without bound; garbage reads the cap.
    judged = judged_duration_number(high)
    if judged is None or not 0 < judged <= MAX_TIMEOUT_SECONDS:
        return MAX_TIMEOUT_SECONDS
    return judged


def _usable(value: Any, high: float, *, allow_text: bool = False) -> float | None:
    # Exact/canonical only (duration authority): shadow-digit
    # text and evil subclass hooks forged timeouts via float().
    if type(value) is str and not allow_text:
        return None
    number = judged_duration_number(value)
    if number is None or not 0 < number <= _judged_high(high):
        return None
    return number


def timeout_seconds_or_default(
    value: Any, default: float, *, high: float = MAX_TIMEOUT_SECONDS
) -> float:
    """Judged timeout seconds, else the caller's safe ``default``."""
    judged = _usable(value, high)
    if judged is not None:
        return judged
    fallback = _usable(default, high)
    return fallback if fallback is not None else 10.0


def timeout_seconds_or_none(
    value: Any, *, high: float = MAX_TIMEOUT_SECONDS
) -> float | None:
    """Judged timeout seconds or ``None`` (absent/garbage).

    Numeric text (env/config/stored rows) is parsed, then judged
    by the same rule: ``"inf"``/``"nan"``/huge/bool/container
    never read as a usable wait.
    """
    return _usable(value, high, allow_text=True)


def timeout_seconds_judged(
    value: Any, default: float, *, high: float = MAX_TIMEOUT_SECONDS
) -> float:
    """Judged timeout (numeric text allowed), else ``default``."""
    judged = timeout_seconds_or_none(value, high=high)
    if judged is not None:
        return judged
    fallback = _usable(default, high)
    return fallback if fallback is not None else 10.0


def retry_allowed(value: Any) -> bool:
    """Retry after timeout only for a true ``True`` (fail-closed:
    ``"false"``/garbage never re-runs a timed-out operation)."""
    return value is True
