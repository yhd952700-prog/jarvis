"""Renewal shape judgement sole authority (renewal-check 2026-12-27).

Probes before fix: legacy-memory env TTL ``999999999999`` crashed
the renewal ``timedelta`` (OverflowError) mid-migration; garbage
TTL (bool/float/string/container/negative) crashed or renewed
into the past while counting as refreshed; garbage tag items
(incl. a secret-bearing dict) rode into the rewritten tags;
checkpoint re-stamp crashed on container identity and stamped
bool/float/string ids; garbage discard seq (bool/string/float/
negative) deleted checkpoints, container crashed; garbage
stale-window crashed and NaN max_age read as "nothing stale"
(fake fresh, renewal never queued).

Shape only: a renewal span is a real int of days in [1, 3650]
(env text clamps, garbage falls back to the caller's default);
tags kept across a renewal are bounded text only; checkpoint
identity is a real positive int id + bounded text hash +
non-negative int count; a discard/stale floor is a real
non-negative int; a stale window is a finite non-negative
number and a limit a real positive int -- garbage never stamps,
never deletes, and never reads as fresh.
"""
from __future__ import annotations

import math
import os
from typing import Any, List, Optional, Tuple

__all__ = [
    "checkpoint_identity_or_none",
    "clean_renewal_tags",
    "env_renewal_days",
    "renewal_days_or_none",
    "seq_floor_or_none",
    "stale_limit_or_none",
    "stale_window_or_none",
]

MAX_RENEWAL_DAYS = 3650
_MAX_TAG_LEN = 256
_MAX_TAGS = 64
_MAX_HASH_LEN = 256


def renewal_days_or_none(value: Any) -> Optional[int]:
    """Real int renewal days in [1, 3650], else None (refuse)."""
    if isinstance(value, bool) or not isinstance(value, int):
        return None
    return value if 1 <= value <= MAX_RENEWAL_DAYS else None


def env_renewal_days(name: str, default: int) -> int:
    """Env renewal days: int text clamps into [1, 3650], else default."""
    raw = (os.environ.get(name) or "").strip()
    if not raw:
        return default
    try:
        days = int(raw)
    except ValueError:
        return default
    return min(MAX_RENEWAL_DAYS, max(1, days))


def clean_renewal_tags(value: Any) -> List[str]:
    """Tags surviving a renewal: bounded text only, order kept."""
    if not isinstance(value, list):
        return []
    out: List[str] = []
    for item in value:
        if isinstance(item, str) and item and len(item) <= _MAX_TAG_LEN:
            if item not in out:
                out.append(item)
        if len(out) >= _MAX_TAGS:
            break
    return out


def checkpoint_identity_or_none(
        checkpoint_id: Any, end_link_hash: Any,
        event_count: Any) -> Optional[Tuple[int, str, int]]:
    """Judged (id, hash, count) for a re-stamp, else None."""
    if isinstance(checkpoint_id, bool) \
            or not isinstance(checkpoint_id, int) \
            or not 1 <= checkpoint_id <= 2 ** 63 - 1:
        return None
    if not isinstance(end_link_hash, str) \
            or not end_link_hash \
            or len(end_link_hash) > _MAX_HASH_LEN:
        return None
    if isinstance(event_count, bool) \
            or not isinstance(event_count, int) \
            or not 0 <= event_count <= 2 ** 63 - 1:
        return None
    return checkpoint_id, end_link_hash, event_count


def seq_floor_or_none(value: Any) -> Optional[int]:
    """Real non-negative seq floor, else None."""
    if isinstance(value, bool) or not isinstance(value, int):
        return None
    return value if 0 <= value <= 2 ** 63 - 1 else None


def stale_window_or_none(value: Any) -> Optional[float]:
    """Finite non-negative stale window seconds, else None."""
    if isinstance(value, bool) \
            or not isinstance(value, (int, float)):
        return None
    judged = float(value)
    if not math.isfinite(judged) or judged < 0:
        return None
    return judged


def stale_limit_or_none(value: Any) -> Optional[int]:
    """Real positive stale-queue limit, else None."""
    if isinstance(value, bool) or not isinstance(value, int):
        return None
    return value if 1 <= value <= 100000 else None
