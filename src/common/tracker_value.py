"""Login-attempt tracker judgement sole authority (tracker-check
2026-12-27).

Before this, ``LoginAttemptTracker`` trusted every shape:
``success="false"`` (truthy) read SUCCESS and never locked out,
container user/ip crashed unhashable, container reason/method
rode verbatim into the result (secret repr included), and
inf/NaN/negative thresholds or windows silently disabled
lockout.  Tampered attempt/lockout rows crashed the checks and
cleanup, and an inf lockout was permanent.

Principal judgement delegates to ``principal_names``; epoch and
text judgement delegate to ``session_value``.  No second copy.
"""
from __future__ import annotations

import math
from typing import Any, Optional

from .principal_names import principal_or_none
from .session_value import session_epoch_or_none, session_text_clean

MAX_ATTEMPTS_CAP = 1000
LOCKOUT_DURATION_CAP = 30 * 24 * 3600
WINDOW_CAP = 30 * 24 * 3600
IP_MAX_CHARS = 64
REASON_MAX_CHARS = 512


def tracker_principal_or_none(value: Any) -> Optional[str]:
    return principal_or_none(value)


def tracker_ip_or_none(value: Any) -> Optional[str]:
    """Bounded single-line IP label; garbage reads None."""
    text = session_text_clean(value, IP_MAX_CHARS)
    if not text or any(ch.isspace() for ch in text):
        return None
    return text


def tracker_reason_clean(value: Any) -> str:
    """Failure reason: garbage reads empty, never a repr."""
    return session_text_clean(value, REASON_MAX_CHARS)


def tracker_epoch_or_none(value: Any) -> Optional[float]:
    return session_epoch_or_none(value)


def tracker_count_or_none(value: Any, cap: int) -> Optional[int]:
    """Real int in [1, cap]; bool/float/str garbage reads None."""
    if type(value) is not int or type(cap) is not int:
        return None
    return value if 1 <= value <= cap else None


def tracker_seconds_or_none(value: Any, cap: int) -> Optional[float]:
    """Finite positive seconds within cap; garbage reads None."""
    if type(value) not in (int, float):
        return None
    number = float(value)
    if not math.isfinite(number) or type(cap) is not int \
            or not 0 < number <= cap:
        return None
    return number


def tracker_attempt_failed(attempt: Any, now: float,
                           window: float) -> bool:
    """A stored row counts only as a real failure in-window.

    Tampered rows (string success, NaN/container timestamp,
    non-row garbage) never count and never crash the check.
    """
    if getattr(attempt, "success", None) is not False:
        return False
    ts = tracker_epoch_or_none(getattr(attempt, "timestamp", None))
    return ts is not None and (now - ts) <= window


def tracker_lockout_active(unlock_time: Any, now: float) -> bool:
    """Real finite future unlock time only; inf/container
    lockouts read inactive instead of permanent/crashing."""
    ts = tracker_epoch_or_none(unlock_time)
    return ts is not None and type(now) in (int, float) \
        and math.isfinite(now) and now < ts
