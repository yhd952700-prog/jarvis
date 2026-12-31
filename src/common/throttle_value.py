"""Throttle boundary validation (throttle-check 2026-12-27).

Single authority for gateway throttle shapes that rate_value /
rate_counting do not cover: identity timeout/queue env seconds,
limiter construction params, scope lists, rate-limit header info,
middleware path/proxy lists and the global per-minute limit.
Judgement delegates: durations to duration_value, int rates to
rate_value, the respect-scopes flag to restart_value.judged_flag
(only a real True respects scopes, so a garbage "false" can never
let a scope bucket override the global budget).

Traps killed: env ``inf``/``1e308`` identity timeouts that never
time out, garbage capacity/refill stored at construction and
crashing every request at first bucket creation, bare-string
scopes/paths/proxies split into single characters (a bare path
string matched every route), and garbage header info crashing
the 429 path or riding a container repr into a response header.
Invalid values land on shipped defaults, never on unlimited.
"""
from __future__ import annotations
from src.common.policy_value import finite_number_or_none

import math
import time
from typing import Any, Optional, Tuple

from .duration_value import duration_or_default
from .rate_value import clamped_rate, rate_or_default
from .restart_value import judged_flag

MAX_CAPACITY = 1000000
MAX_BUCKETS = 1000000
MAX_RETRY_AFTER = 86400


def env_seconds(raw: Any, *, default: float, low: float,
                high: float) -> float:
    """Env/config seconds if finite and in ``[low, high]``."""
    return duration_or_default(raw, default, low=low, high=high)


def capacity_or_default(value: Any, default: int = 100) -> int:
    return rate_or_default(value, default, low=1, high=MAX_CAPACITY)


def refill_rate_or_default(value: Any, default: float = 1.0) -> float:
    return duration_or_default(value, default, low=0.001, high=10000.0)


def max_buckets_or_default(value: Any, default: int = 4096) -> int:
    return rate_or_default(value, default, low=1, high=MAX_BUCKETS)


def respect_scopes_flag(value: Any) -> bool:
    return judged_flag(value)


def judged_scopes(value: Any) -> list:
    """Scope names: bare string is one scope, garbage rows dropped."""
    if type(value) is str:
        value = [value]
    if type(value) not in (list, tuple):
        return []
    return [item for item in value
            if type(item) is str and 0 < len(item) <= 64]


def judged_paths(value: Any) -> Tuple[str, ...]:
    """Protected path prefixes; bare string is one path."""
    if type(value) is str:
        value = [value]
    if type(value) not in (list, tuple):
        return ()
    return tuple(
        item for item in value
        if type(item) is str and item.startswith("/")
        and len(item) <= 512 and "\x00" not in item)


def judged_proxies(value: Any) -> Tuple[str, ...]:
    """Trusted proxy entries; bare string is one entry.

    Network judgement itself stays with proxy_value at use time.
    """
    if type(value) is str:
        value = [value]
    if type(value) not in (list, tuple):
        return ()
    # Exact container slice + cap: subclass iteration hooks must
    # never materialize unbounded entries (proxy-check-b).
    return tuple(item for item in value[:1000]
                 if type(item) is str and 0 < len(item) <= 128)


def global_limit_or_zero(value: Any) -> int:
    """Per-minute global limit; garbage/bool reads disabled (0)."""
    if isinstance(value, bool):
        return 0
    return clamped_rate(value, default=0, low=0, high=MAX_CAPACITY)


def judged_text(value: Any, *, max_len: int = 512) -> Optional[str]:
    if type(max_len) is not int:
        return None
    if type(value) is str and 0 < len(value) <= max_len:
        return value
    return None


def header_info(info: Any) -> Tuple[int, int, int]:
    """(limit, remaining, reset) judged ints from limiter info."""
    if type(info) is not dict:
        return 100, 0, 0
    limit = rate_or_default(info.get("limit"), 100,
                            low=1, high=MAX_CAPACITY)
    remaining = clamped_rate(info.get("remaining"), default=0,
                             low=0, high=MAX_CAPACITY)
    reset_raw = info.get("reset")
    reset = 0
    if isinstance(reset_raw, (int, float)) \
            and not isinstance(reset_raw, bool) \
            and math.isfinite(float(reset_raw)) and reset_raw > 0:
        reset = int(min(float(reset_raw), time.time() + MAX_RETRY_AFTER))
    return limit, remaining, reset


def retry_after_seconds(reset: int) -> int:
    number = finite_number_or_none(reset)
    if number is None:
        return MAX_RETRY_AFTER if type(reset) is int and reset > 0 else 1
    wait = int(number - time.time())
    return max(1, min(MAX_RETRY_AFTER, wait))


def judged_failure_stamps(values: Any, *, now: float,
                          window: float) -> list:
    """Login-failure stamps inside the window; garbage/future dropped.

    One stock bad row (text/NULL/inf) must not poison the whole
    table into the memory fallback (throttle bypass), and a
    far-future stamp must not lock a principal out forever.
    """
    now = finite_number_or_none(now)
    window = finite_number_or_none(window)
    if now is None or window is None \
            or type(values) not in (list, tuple):
        return []
    cutoff = now - window
    out = []
    for v in values:
        if type(v) not in (int, float):
            continue
        f = float(v)
        if math.isfinite(f) and cutoff <= f <= now + 60:
            out.append(f)
    return sorted(out)


def judged_throttle_key(value: Any) -> str:
    """Counter key: real bounded text only, garbage reads empty."""
    return value if type(value) is str and len(value) <= 512 else ""


def judged_throttle_limit(value: Any, default: int = 5) -> int:
    return rate_or_default(value, default, low=1, high=100000)


def judged_throttle_keys(value: Any) -> list:
    """[(key, limit)] judged; bare/garbage rows dropped, deduped."""
    if type(value) not in (list, tuple):
        return []
    out, seen = [], set()
    for row in value:
        if type(row) not in (list, tuple) or len(row) != 2:
            continue
        key = judged_throttle_key(row[0])
        if not key or key in seen:
            continue
        seen.add(key)
        out.append((key, judged_throttle_limit(row[1])))
    return out


def judged_rowid(value: Any) -> Optional[int]:
    if type(value) is not int:
        return None
    return value if value > 0 else None
