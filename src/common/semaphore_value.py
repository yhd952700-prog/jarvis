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
from src.common.policy_value import finite_number_or_none, is_exact_int

MAX_WORKERS = 64
MAX_TASKS_PER_THREAD = 100000
MAX_QUEUE = 100000
MAX_ATTEMPT_LIMIT = 10000
MAX_ATTEMPT_WINDOW = 7 * 24 * 3600
MAX_TIER_LIMIT = 1000000
MAX_TIER_WINDOW = 7 * 24 * 3600
MAX_TIMEOUT = 86400.0


_exact_int = is_exact_int  # sole authority (ci-other-cluster-a18)


def _exact_number(value: Any) -> bool:
    return type(value) in (int, float)


def count_or_raise(value: Any, name: str, *, minimum: int,
                   maximum: int) -> int:
    if not _exact_int(value) or type(minimum) is not int \
            or type(maximum) is not int \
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

    # Ideographic full stop / ratio-colon spellings are second
    # buckets beside the dot/colon name (semaphore-check-d):
    # alice\u3002bob never counted toward alice.bob.  Fold
    # BEFORE the grant judgement (ci43): the identity authority
    # refuses the ideographic spellings outright, so folding
    # after it never ran and the scope read None instead of
    # the one true bucket.
    if type(value) is str:
        value = value.replace("\u3002", ".") \
            .replace("\uff61", ".") \
            .replace("\u2236", ":") \
            .replace("\ua789", ":")
    judged = grant_id_or_none(value)
    if judged is None and type(value) is str:
        # Action composite over a bare email
        # (semaphore-check-c): ``recover:bob@example.com``
        # is the recovery bucket; the grant authority refuses
        # prefix:email as a labelled identity, so judge the
        # two real action prefixes (activate/recover, the
        # identity-kernel callers) and the email separately.
        head, sep, tail = value.partition(":")
        if sep and head.casefold() in ("activate", "recover") \
                and "@" in tail \
                and grant_id_or_none(tail) == tail:
            judged = f"{head.casefold()}:{tail}"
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
MAX_TIER_SCAN = 100000


def tiers_snapshot(value: Any) -> dict:
    """Judged deep copy of tier configs; invalid tiers are dropped.

    First declared spelling wins (semaphore-check-c): a
    strip/case/fullwidth shadow of ``free`` overwrote the real
    tier last-wins and widened its limit; the scan is bounded
    so a tampered 200k-tier table cannot burn the check path.
    The scan is wide (semaphore-check-d): 20000 garbage tier
    rows hid the real tier past the old 10000 scan cap.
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
        # ASCII canonical counter only (semaphore-check-d):
        # Unicode-digit / leading-zero spellings rode as second
        # worker identities beside the real name.
        if type(item) is str and item.startswith("jarvis-export-"):
            suffix = item[14:]
            if suffix.isascii() and suffix.isdigit() \
                    and not suffix.startswith("0") \
                    and len(suffix) <= 13 and int(suffix) <= 10 ** 12:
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
    if type(minimum) is not int:
        minimum = 1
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
        # Wide bounded scan (semaphore-check-d): 20000 garbage
        # tokens hid the real grants past the old 10000 scan
        # cap and the ledger read empty (over-admit). Past the
        # scan cap the unscanned tail may hold real grants, so
        # the count reads full (fail closed), never empty.
        judged_grants = set()
        for token in islice(grants, 100000):
            if hashable_token(token):
                judged_grants.add(token)
                if len(judged_grants) >= 10000:
                    break
        if len(grants) > 100000 and len(judged_grants) < judged_cap:
            return judged_cap, judged_grants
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
        # Cheap shape prefilter before the identity authority:
        # garbage tokens never burn the ledger reconcile.
        if not 1 <= len(value) <= 256 or any(
                char.isspace() or ord(char) < 32
                or char in ";|?#,<>!" for char in value):
            return False
        return scope_id_or_none(value) == value
    return False


# --- semaphore-check-d residual shapes (20261228) ---
# Tiered bucket keys joined judged segments with bare colons,
# so (space="a:b", bot="c") and (space="a", bot="b:c") shared
# one rate bucket; ExportPool tampered bounds widened past the
# caps the pool was built with; AttemptLimiter shadow-spelled
# rows (``Alice`` beside ``alice``) hid attempts, future-dated
# stock events locked a key forever, and a tampered event
# table/lock crashed the check face.

POOL_BUILT_MISSING = object()


def bucket_key(*segments: Any) -> Optional[str]:
    """Collision-free counting-bucket key from judged segments.

    Length-prefixed, so segment boundaries can never shift:
    ``("a:b", "c")`` and ``("a", "b:c")`` are different
    buckets. Garbage segment reads None (fail closed).
    """
    judged = []
    for segment in segments:
        name = scope_id_or_none(segment)
        if name is None:
            return None
        judged.append(f"{len(name)}:{name}")
    return "|".join(judged)


def pool_queue_cap_read(value: Any, built: Any) -> Optional[int]:
    """Queue bound read against the built bound: a tampered
    current bound never widens past built (None current after
    a finite built bound reads built, never unbounded); a
    missing/garbage built bound reads 0 (full, fail closed).
    An unbounded built bound keeps the judged current read."""
    if built is POOL_BUILT_MISSING:
        return 0
    if built is None:
        return pool_queue_read(value)
    try:
        built_judged = queue_bound_or_raise(built)
    except ValueError:
        return 0
    if built_judged is None:
        return 0
    try:
        current = queue_bound_or_raise(value)
    except ValueError:
        return built_judged
    if current is None:
        return built_judged
    return min(current, built_judged)


MAX_ATTEMPT_KEYS = 10000
MAX_ATTEMPT_EVENTS = 10000
MAX_ATTEMPT_SCAN = 100000


def attempt_events_judged(rows: Any, *, now: float,
                          window: Optional[float] = None) -> list:
    """Judged attempt timestamps: exact list, finite stamps at
    or before ``now`` (future stock events never lock a key
    forever), inside ``window`` when given. Head+tail scan so
    a garbage prefix/tail cannot hide the real events."""
    now = finite_number_or_none(now)
    if window is not None:
        window = finite_number_or_none(window)
        if window is None:
            return []
    if now is None or type(rows) is not list:
        return []
    if len(rows) <= MAX_ATTEMPT_SCAN:
        scanned = rows
    else:
        half = MAX_ATTEMPT_SCAN // 2
        scanned = rows[:half] + rows[-half:]
    out = []
    for raw in scanned:
        stamp = timestamp_or_none(raw)
        if stamp is None or stamp > now:
            continue
        if window is not None and now - stamp >= window:
            continue
        out.append(stamp)
    return out[-MAX_ATTEMPT_EVENTS:]


def attempt_table_judged(value: Any) -> dict:
    """Judged attempt table: exact dict, scope-judged keys,
    shadow spellings merged (``Alice`` rows count toward
    ``alice``), wide bounded scan so garbage keys cannot hide
    the real key, at most MAX_ATTEMPT_KEYS judged keys."""
    if type(value) is not dict:
        return {}
    out: dict = {}
    for key, rows in islice(value.items(), MAX_ATTEMPT_SCAN):
        judged_key = scope_id_or_none(key)
        if judged_key is None:
            continue
        judged_rows = rows if type(rows) is list else []
        if judged_key in out:
            merged = out[judged_key] + judged_rows[:MAX_ATTEMPT_SCAN]
            out[judged_key] = merged[-MAX_ATTEMPT_SCAN:]
        elif len(out) < MAX_ATTEMPT_KEYS:
            out[judged_key] = judged_rows
    return out
