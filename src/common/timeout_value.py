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

import math
from typing import Any

__all__ = [
    "retry_allowed",
    "timeout_seconds_judged",
    "timeout_seconds_or_default",
    "timeout_seconds_or_none",
]

#: No single wait in Jarvis legitimately exceeds a day; beyond
#: that the value is malformed (and overflows platform timers).
MAX_TIMEOUT_SECONDS = 86400.0


def _usable(value: Any, high: float) -> float | None:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    try:
        number = float(value)
    except (TypeError, ValueError, OverflowError):
        return None
    if not math.isfinite(number) or not 0 < number <= high:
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
    if isinstance(value, str):
        try:
            value = float(value.strip())
        except (TypeError, ValueError, OverflowError):
            return None
    return _usable(value, high)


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
