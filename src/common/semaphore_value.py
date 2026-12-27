"""Semaphore/counting shape judging — sole authority for slot bounds.

Counting bounds are decisions, not hints: a NaN queue bound compares
False against every depth (silently unbounded), a bool limit reads as
1, a container key crashes or reprs into a bucket identity, and a
mutated bound must never widen a live pool/limiter. Garbage fails
closed (ValueError at construction, refusal at check time).
"""
from __future__ import annotations

import math
from typing import Any, Optional

MAX_WORKERS = 64
MAX_TASKS_PER_THREAD = 100000
MAX_QUEUE = 100000
MAX_ATTEMPT_LIMIT = 10000
MAX_ATTEMPT_WINDOW = 7 * 24 * 3600
MAX_TIER_LIMIT = 1000000
MAX_TIER_WINDOW = 7 * 24 * 3600
MAX_TIMEOUT = 86400.0


def count_or_raise(value: Any, name: str, *, minimum: int,
                   maximum: int) -> int:
    if isinstance(value, bool) or not isinstance(value, int) \
            or not minimum <= value <= maximum:
        raise ValueError(f"invalid {name}")
    return value


def queue_bound_or_raise(value: Any) -> Optional[int]:
    if value is None:
        return None
    return count_or_raise(value, "max_queue", minimum=0, maximum=MAX_QUEUE)


def timeout_or_raise(value: Any) -> Optional[float]:
    if value is None:
        return None
    if isinstance(value, bool) or not isinstance(value, (int, float)) \
            or not math.isfinite(value) or not 0 < value <= MAX_TIMEOUT:
        raise ValueError("invalid timeout")
    return float(value)


def scope_id_or_none(value: Any) -> Optional[str]:
    """Single-line identity for a counting bucket; garbage reads None."""
    if not isinstance(value, str):
        return None
    text = value.strip()
    if not text or len(text) > 512 or any(
            ord(ch) < 32 or ord(ch) == 127 for ch in text):
        return None
    return text


def attempt_params_or_none(limit: Any, window: Any) -> Optional[tuple]:
    if isinstance(limit, bool) or not isinstance(limit, int) \
            or not 1 <= limit <= MAX_ATTEMPT_LIMIT:
        return None
    if isinstance(window, bool) \
            or not isinstance(window, (int, float)) \
            or not math.isfinite(window) \
            or not 0 < window <= MAX_ATTEMPT_WINDOW:
        return None
    return (limit, float(window))


def tier_config_or_none(cfg: Any) -> Optional[dict]:
    if not isinstance(cfg, dict):
        return None
    limit, window = cfg.get("limit"), cfg.get("window")
    if isinstance(limit, bool) or not isinstance(limit, int) \
            or not 1 <= limit <= MAX_TIER_LIMIT:
        return None
    if isinstance(window, bool) or not isinstance(window, int) \
            or not 1 <= window <= MAX_TIER_WINDOW:
        return None
    return {"limit": limit, "window": window}


def tiers_snapshot(value: Any) -> dict:
    """Judged deep copy of tier configs; invalid tiers are dropped."""
    if not isinstance(value, dict):
        return {}
    out = {}
    for name, cfg in value.items():
        judged_name = scope_id_or_none(name)
        judged_cfg = tier_config_or_none(cfg)
        if judged_name is not None and judged_cfg is not None:
            out[judged_name] = judged_cfg
    return out


def timestamp_or_none(value: Any) -> Optional[float]:
    if isinstance(value, bool) or not isinstance(value, (int, float)) \
            or not math.isfinite(value):
        return None
    return float(value)


# --- pool-check-b residual shapes (20261227) ---
# ExportPool tampered internals crashed/hung: garbage queue/
# workers/counter/lock, ``_shutdown="false"`` truthy so no worker
# ever spawned (run timed out), bound properties read garbage.

def pool_counter_judged(value: Any) -> int:
    """Worker counter: true nonneg int only, else 0."""
    if isinstance(value, bool) or not isinstance(value, int) \
            or value < 0:
        return 0
    return min(value, 10 ** 12)


def pool_bound_read(value: Any, *, minimum: int, maximum: int,
                    fallback: int) -> int:
    """Bound property read face: judged bound, garbage reads the
    fail-closed fallback (never the garbage shape)."""
    try:
        return count_or_raise(value, "bound", minimum=minimum,
                              maximum=maximum)
    except ValueError:
        return fallback


def pool_queue_read(value: Any) -> Optional[int]:
    """Queue bound read face: None stays unbounded, a judged
    bound stays, garbage reads 0 (full, fail closed)."""
    if value is None:
        return None
    try:
        return queue_bound_or_raise(value)
    except ValueError:
        return 0


# --- semaphore-check-b residual shapes (20261227) ---
# LocalScheduler caps accepted NaN/inf/huge (NaN slots compare
# False, so claiming never throttled), the knowledge upload
# semaphore accepted 0/NaN/huge/fake stock objects, the dual
# call-slot ledger over-admitted on negative in_use and hung
# on a NaN timeout, and DispatchQueue tampered caps crashed
# or widened. Judged reads below never widen past the cap the
# object was built with.

MAX_CONCURRENCY = 1024
MAX_UPLOAD_CONCURRENCY = 64


def cap_or_raise(value: Any, name: str, *, maximum: int) -> int:
    """Construction cap: exact int in [1, maximum] or ValueError."""
    return count_or_raise(value, name, minimum=1, maximum=maximum)


def cap_read(value: Any, *, built_cap: Any, maximum: int,
             minimum: int = 1) -> int:
    """Tampered-cap read: judged current value, never above the
    built cap; garbage reads the built cap itself."""
    built = pool_bound_read(built_cap, minimum=minimum,
                            maximum=maximum, fallback=minimum)
    current = pool_bound_read(value, minimum=minimum,
                              maximum=maximum, fallback=built)
    return min(current, built)


def slots_or_default(value: Any, default: int, *, maximum: int) -> int:
    """Module-global slot count: garbage reads the factory
    default, never 0 (deadlock) or huge (unbounded)."""
    return pool_bound_read(value, minimum=1, maximum=maximum,
                           fallback=default)


def slot_timeout_or_none(value: Any) -> Optional[float]:
    """Call-slot wait budget: finite nonneg seconds or None
    (refuse promptly; a NaN deadline hung the wait forever)."""
    if isinstance(value, bool) or not isinstance(value, (int, float)) \
            or not math.isfinite(value) \
            or not 0 <= value <= MAX_TIMEOUT:
        return None
    return float(value)


def call_slot_ledger(in_use: Any, grants: Any, *, cap: int) -> tuple:
    """Reconciled (in_use, grants) for the call-slot ledger.

    A real grant set is the truth (its size is the count);
    garbage grants read empty and a garbage count reads the
    grants size, so a negative/tampered count can never
    over-admit past ``cap`` and release never goes negative.
    """
    judged_cap = pool_bound_read(cap, minimum=1, maximum=MAX_CONCURRENCY,
                                 fallback=1)
    if type(grants) is set:
        judged_grants = {token for token in grants
                         if hashable_token(token)}
        return min(len(judged_grants), judged_cap), judged_grants
    if isinstance(in_use, bool) or not isinstance(in_use, int) \
            or in_use < 0:
        return 0, set()
    return min(in_use, judged_cap), set()


def hashable_token(value: Any) -> bool:
    try:
        hash(value)
    except Exception:
        return False
    return True
