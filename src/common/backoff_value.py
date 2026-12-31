"""Backoff judgement (backoff-check 20261227).

Residual backoff surfaces after the 2026-12-26 retry sweep: the local
scheduler's stored backoff triple (tampered stock rows crashed
``float(row)`` / jumped straight to the cap on a negative base, and an
unbounded finite cap overflowed the ``retry_at`` timedelta), the
provider ``Retry-After`` header parser (``nan`` rode through as a NaN
delay), the provider retry delay's attempt/base shapes, and the
coordination lock backoff (a huge attempt overflowed ``1.5 ** attempt``
before ``min()`` could cap it). This module is the single authority:
only true finite numbers count, everything is bounded, garbage reads
the caller's default -- never a crash, never an unbounded sleep.
"""
from __future__ import annotations

import math
import random
from typing import Any, Optional

__all__ = [
    "MAX_BACKOFF_SECONDS",
    "MAX_MULTIPLIER",
    "attempt_or_default",
    "bounded_seconds",
    "bounded_multiplier",
    "exponential_delay",
    "retry_after_header",
    "jitter_factor",
    "jittered_delay",
    "positive_jitter_delay",
    "finite_number_or_none",
    "judged_reconnect_backoff_ms",
]

#: Same band as the scheduler's delay_seconds bound (366 days): a
#: retry_at timedelta built on anything larger can overflow.
MAX_BACKOFF_SECONDS = 366 * 86400.0
MAX_MULTIPLIER = 1000.0


def _finite_number(value: Any) -> Optional[float]:
    # envelope-check-b: exact types only (evil int/float hooks never
    # run) and giant ints bound before float() (10**400 crashed
    # OverflowError instead of reading garbage).
    if type(value) is int:
        if abs(value) > 10 ** 18:
            return None
        return float(value)
    if type(value) is not float:
        return None
    return value if math.isfinite(value) else None


def finite_number_or_none(value: Any) -> Optional[float]:
    """Exact finite number or None; never a hook, never a crash."""
    return _finite_number(value)


def attempt_or_default(value: Any, default: int = 1,
                       *, lo: int = 0, hi: int = 10000) -> int:
    """True int attempt clamped to [lo, hi]; garbage reads default."""
    if type(value) is not int or type(lo) is not int \
            or type(hi) is not int:
        return default
    return max(lo, min(hi, value))


def judged_reconnect_backoff_ms(attempt: Any, *, base_ms: Any = 500,
                                cap_ms: Any = 30000,
                                jitter: Any = None):
    """(ms, reason): exponential backoff with full jitter, judged.

    Garbage reads (None, stable reason); the ceiling never exceeds
    the backoff band, so a huge finite cap is not an unbounded
    sleep.  ``jitter=None`` draws a fresh fraction.
    """
    if type(attempt) is not int or attempt < 0:
        return None, "bad_attempt"
    base = _finite_number(base_ms)
    cap = _finite_number(cap_ms)
    if base is None or cap is None or base < 0 or cap < 0:
        return None, "bad_backoff"
    if jitter is None:
        frac = random.random()
    else:
        judged = _finite_number(jitter)
        if judged is None:
            return None, "bad_jitter"
        frac = min(1.0, max(0.0, judged))
    ceiling = min(cap, base * (2 ** min(attempt, 16)),
                  MAX_BACKOFF_SECONDS * 1000.0)
    return int(ceiling * frac), None


def bounded_seconds(value: Any, default: float,
                    *, lo: float = 0.0,
                    hi: float = MAX_BACKOFF_SECONDS) -> float:
    """Finite seconds clamped to [lo, hi]; garbage/negative -> default.

    A negative base/cap is garbage, not a clamp-to-zero choice: the old
    scheduler read a negative base as "jump to the cap".
    """
    number = _finite_number(value)
    lo_n, hi_n = _finite_number(lo), _finite_number(hi)
    if number is None or number < 0 or lo_n is None or hi_n is None:
        return default
    return max(lo_n, min(hi_n, number))


def bounded_multiplier(value: Any, default: float = 2.0) -> float:
    """Finite multiplier in [1, MAX_MULTIPLIER]; garbage -> default."""
    number = _finite_number(value)
    if number is None or number < 1:
        return default
    return min(MAX_MULTIPLIER, number)


def exponential_delay(*, base: Any, multiplier: Any, cap: Any,
                      attempt: Any, default_base: float = 2.0,
                      default_multiplier: float = 2.0,
                      default_cap: float = 300.0) -> float:
    """Overflow-safe capped exponential delay from judged shapes."""
    judged_base = bounded_seconds(base, default_base)
    judged_cap = bounded_seconds(cap, default_cap)
    judged_mult = bounded_multiplier(multiplier, default_multiplier)
    judged_attempt = attempt_or_default(attempt, 1, lo=1)
    if judged_base <= 0 or judged_cap <= 0:
        return 0.0
    if judged_base >= judged_cap or judged_mult <= 1:
        return min(judged_base, judged_cap)
    if judged_attempt - 1 >= math.ceil(
            (math.log(judged_cap) - math.log(judged_base))
            / math.log(judged_mult)):
        return judged_cap
    return min(judged_cap,
               judged_base * (judged_mult ** (judged_attempt - 1)))


def retry_after_header(raw: Any, *, cap: float = 60.0) -> Optional[float]:
    """Judge a ``Retry-After`` header value (seconds or HTTP-date).

    Only true text / true finite numbers count; ``nan``/``inf`` text,
    containers and bools are ignored (None), never a NaN delay.
    """
    judged_cap = _finite_number(cap)
    cap = 60.0 if judged_cap is None or judged_cap < 0 else judged_cap
    if type(raw) not in (str, int, float):
        return None
    if type(raw) in (int, float):
        seconds = _finite_number(raw)
        if seconds is None or seconds <= 0:
            return None
        return min(seconds, cap)
    text = raw.strip()
    if not text or len(text) > 128:
        return None
    try:
        seconds = float(text)
    except ValueError:
        try:
            from email.utils import parsedate_to_datetime
            import time as _time

            seconds = parsedate_to_datetime(text).timestamp() \
                - _time.time()
        except Exception:  # noqa: BLE001 - garbage header ignored
            return None
    if not math.isfinite(seconds) or seconds <= 0:
        return None
    return min(seconds, cap)


def jitter_factor(value: Any, default: float = 0.1) -> float:
    """Finite jitter factor clamped to [0, 1]; garbage -> default."""
    number = _finite_number(value)
    if number is None:
        return default
    return max(0.0, min(1.0, number))


def _judged_delay_cap(delay: Any, cap: Any):
    judged_delay = _finite_number(delay)
    judged_delay = 0.0 if judged_delay is None or judged_delay < 0 \
        else min(judged_delay, MAX_BACKOFF_SECONDS)
    judged_cap = _finite_number(cap) if cap is not None else None
    if judged_cap is not None:
        judged_cap = max(0.0, min(judged_cap, MAX_BACKOFF_SECONDS))
    return judged_delay, judged_cap


def jittered_delay(delay: Any, factor: Any, *, cap: Any = None,
                   rng: Any = None) -> float:
    """Symmetric jitter around a judged delay, clamped to [0, cap].

    Jitter-check: _JitterWait took the factor/delay raw (garbage
    crashed, NaN slept NaN) and could push past max_delay. The cap
    is applied after jitter, so a configured maximum is a maximum.
    """
    judged_delay, judged_cap = _judged_delay_cap(delay, cap)
    amount = judged_delay * jitter_factor(factor)
    uniform = getattr(rng, "uniform", None) if rng is not None \
        else random.uniform
    spread = uniform(-amount, amount) if callable(uniform) else 0.0
    result = max(0.0, judged_delay + spread)
    return result if judged_cap is None else min(result, judged_cap)


def positive_jitter_delay(delay: Any, factor: Any, *, cap: Any = None,
                          rng: Any = None) -> float:
    """Upward-only jitter on a judged delay, clamped to [0, cap].

    Jitter-check: the supervisor restart wait added up to +25% on
    top of backoff_max_s and the coordination lock wait up to +50%
    on top of its max sleep; both named maxima were not maxima.
    """
    judged_delay, judged_cap = _judged_delay_cap(delay, cap)
    amount = judged_delay * jitter_factor(factor, 0.0)
    uniform = getattr(rng, "uniform", None) if rng is not None \
        else random.uniform
    result = judged_delay + (uniform(0.0, amount)
                             if callable(uniform) else 0.0)
    return result if judged_cap is None else min(result, judged_cap)
