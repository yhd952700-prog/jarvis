"""Semaphore/counting shape judging — sole authority for slot bounds.

Counting bounds are decisions, not hints: a NaN queue bound compares
False against every depth (silently unbounded), a bool limit reads as
1, a container key crashes or reprs into a bucket identity, and a
mutated bound must never widen a live pool/limiter. Garbage fails
closed (ValueError at construction, refusal at check time).
"""
from __future__ import annotations

import math
from itertools import islice
from typing import Any, Optional

MAX_WORKERS = 64
MAX_TASKS_PER_THREAD = 100000
MAX_QUEUE = 100000
MAX_ATTEMPT_LIMIT = 10000
MAX_ATTEMPT_WINDOW = 7 * 24 * 3600
MAX_TIER_LIMIT = 1000000
MAX_TIER_WINDOW = 7 * 24 * 3600
MAX_TIMEOUT = 86400.0


def _exact_int(value: Any) -> bool:
    # Exact type only (semaphore-check-c): an int subclass with
    # comparison hooks claimed any bound in range while carrying
    # 10**9, and the evil object itself rode downstream.
    return type(value) is int


def _exact_number(value: Any) -> bool:
    return type(value) in (int, float)


def count_or_raise(value: Any, name: str, *, minimum: int,
                   maximum: int) -> int:
    if not _exact_int(value) or not minimum <= value <= maximum:
        raise ValueError(f"invalid {name}")
    return value


def queue_bound_or_raise(value: Any) -> Optional[int]:
    if value is None:
        return None
    return count_or_raise(value, "max_queue", minimum=0, maximum=MAX_QUEUE)


def timeout_or_raise(value: Any) -> Optional[float]:
    if value is None:
        return None
    # Exact number + range before float(): evil float hooks
    # forged the comparison, giant ints crashed float().
    if not _exact_number(value) or not 0 < value <= MAX_TIMEOUT \
            or not math.isfinite(value):
        raise ValueError("invalid timeout")
    return float(value)


def scope_id_or_none(value: Any) -> Optional[str]:
    """Counting-bucket identity; garbage reads None.

    Judgement delegates to the grant identity authority
    (semaphore-check-c): fullwidth/namespace/ADS/encoded/
    Windows-device/secret/split-secret/PUA/bidi/leading-mark/
    traversal spellings were second buckets beside the bare
    name, so an attempt limit keyed on ``alice`` never counted
    ``ＡＬＩＣＥ`` / ``agent:alice`` attempts, and an evil str
    subclass forged its strip() into another bucket. Case is
    folded too -- ``Alice`` and ``alice`` are one bucket, never
    two attempt budgets. Composite keys (``activate:<name>``,
    ``llama3:8b``) and café/Chinese/email scopes keep.
    """
    from .grant_value import grant_id_or_none

    judged = grant_id_or_none(value)
    if judged is None:
        return None
    # Edge/double-dot segments are shadow spellings beside the
    # bare bucket (``.alice`` / ``a..b``); inner version dots
    # (``fs.read``) keep.
    if ".." in judged or any(
            segment.startswith(".") or segment.endswith(".")
            for segment in judged.split(":")):
        return None
    return judged.casefold()


def attempt_params_or_none(limit: Any, window: Any) -> Optional[tuple]:
    if not _exact_int(limit) or not 1 <= limit <= MAX_ATTEMPT_LIMIT:
        return None
    if not _exact_number(window) \
            or not 0 < window <= MAX_ATTEMPT_WINDOW \
            or not math.isfinite(window):
        return None
    return (limit, float(window))


def tier_config_or_none(cfg: Any) -> Optional[dict]:
    # Exact dict only: an evil dict subclass get() fabricated a
    # 999999-limit tier out of any config (semaphore-check-c).
    if type(cfg) is not dict:
        return None
    limit, window = cfg.get("limit"), cfg.get("window")
    if not _exact_int(limit) or not 1 <= limit <= MAX_TIER_LIMIT:
        return None
    if not _exact_int(window) or not 1 <= window <= MAX_TIER_WINDOW:
        return None
    return {"limit": limit, "window": window}


MAX_TIERS = 1024
MAX_TIER_SCAN = 10000


def tiers_snapshot(value: Any) -> dict:
    """Judged deep copy of tier configs; invalid tiers are dropped.

    First declared spelling wins (semaphore-check-c): a
    strip/case/fullwidth shadow of ``free`` overwrote the real
    tier last-wins and widened its limit; the scan is bounded
    so a tampered 200k-tier table cannot burn the check path.
    """
    if type(value) is not dict:
        return {}
    out = {}
    for name, cfg in islice(value.items(), MAX_TIER_SCAN):
        if len(out) >= MAX_TIERS:
            break
        judged_name = scope_id_or_none(name)
        if judged_name is None or judged_name in out:
            continue
        judged_cfg = tier_config_or_none(cfg)
        if judged_cfg is not None:
            out[judged_name] = judged_cfg
    return out


def timestamp_or_none(value: Any) -> Optional[float]:
    # Exact number, bounded before float(): a giant int crashed
    # math.isfinite/float() out of the judgement face, and -0.0
    # rode non-canonical (semaphore-check-c).
    if not _exact_number(value) or not -MAX_TIMEOUT * 100000 <= value \
            <= MAX_TIMEOUT * 100000 or not math.isfinite(value):
        return None
    return float(value) + 0.0


# --- pool-check-b residual shapes (20261227) ---
# ExportPool tampered internals crashed/hung: garbage queue/
# workers/counter/lock, ``_shutdown="false"`` truthy so no worker
# ever spawned (run timed out), bound properties read garbage.

def pool_counter_judged(value: Any) -> int:
    """Worker counter: true nonneg int only, else 0."""
    if not _exact_int(value) or value < 0:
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


def pool_history_judged(value: Any) -> list:
    """Export worker history: only judged worker names ride;
    a tampered list kept secret entries as diagnostics
    (pool-check-d). Bounded to the last 256."""
    if type(value) is not list:
        return []
    out = []
    for item in value[-10000:]:
        if type(item) is str and item.startswith("jarvis-export-") \
                and item[14:].isdigit() and len(item) <= 32:
            out.append(item)
    return out[-256:]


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
    if not _exact_number(value) or not 0 <= value <= MAX_TIMEOUT \
            or not math.isfinite(value):
        return None
    return float(value) + 0.0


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
        # Bounded scan (semaphore-check-c): a tampered giant
        # grant set burned every acquire/release reconcile.
        judged_grants = {token for token in islice(grants, 10000)
                         if hashable_token(token)}
        return min(len(judged_grants), judged_cap), judged_grants
    if not _exact_int(in_use) or in_use < 0:
        return 0, set()
    return min(in_use, judged_cap), set()


def hashable_token(value: Any) -> bool:
    """Call-slot token: exact identity shapes only.

    Production tokens are bare ``object()`` identities; exact
    str/int tokens keep, but a secret-shaped or evil-subclass
    token never rides the ledger (semaphore-check-c).
    """
    if type(value) is object:
        return True
    if type(value) is int:
        return -10 ** 12 <= value <= 10 ** 12
    if type(value) is str:
        return scope_id_or_none(value) == value
    return False
