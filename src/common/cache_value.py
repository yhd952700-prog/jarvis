"""Cache shape judgement sole authority (cache-check 2026-12-27).

Residual cache surfaces after cache-sweep/cache-sweep2 (invalidation
and bounded adapter caches), ttl-check (TTL shapes) and clock-check
(BoundedTtlDict stamps). Probes before fix: LRU ``max_size``
bool/float/huge accepted and string crashed; unhashable/container
keys crashed reads; BatchCache bare-string keys iterated characters;
entry/stats garbage rode through and crashed rate/touch math;
disk bad-UTF8/directory-as-file crashed get/cleanup and errors
echoed keys; redis corrupt payload crashed get, ``"false"``
exists/delete read True and ``clear()`` deleted per character of a
string key list; unknown tier echoed the garbage value.

Shape only: a cache key is text, a size/count is a true bounded
int (bool is never a count), tags are a list of text, a redis flag
is True or a positive count, a redis key list is a real sequence of
text/bytes keys. Garbage never rides into errors or stats.
"""
from __future__ import annotations

import math
import os
from typing import Any, List, Optional

from .limit_value import bounded_limit

#: Hard ceiling for in-memory cache entries (host is small; a huge
#: cap is the unbounded growth the cap exists to prevent).
MAX_CACHE_ENTRIES = 1_000_000
#: Counter ceiling: beyond this a count is garbage, not usage.
MAX_CACHE_COUNT = 10 ** 12


def cache_key_or_none(value: Any) -> Optional[str]:
    """Text cache key or None (container/None/bytes are not keys)."""
    return value if isinstance(value, str) else None


def cache_key_or_raise(value: Any) -> str:
    key = cache_key_or_none(value)
    if key is None:
        raise ValueError("cache key must be text")
    return key


def cache_max_size(value: Any) -> int:
    """Judged entry cap in [0, MAX_CACHE_ENTRIES] or ValueError.

    Zero keeps its shipped meaning (constructs, put rejects);
    bool/float/string/huge/negative are never a cap.
    """
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError("max_size must be a bounded integer")
    judged = bounded_limit(value, low=0, high=MAX_CACHE_ENTRIES)
    if judged is None:
        raise ValueError("max_size must be a bounded integer")
    return judged


def cache_count_or_none(value: Any) -> Optional[int]:
    """Non-negative true-int counter or None."""
    if isinstance(value, bool) or not isinstance(value, int):
        return None
    if value < 0 or value > MAX_CACHE_COUNT:
        return None
    return value


def cache_count_or_raise(value: Any, name: str) -> int:
    judged = cache_count_or_none(value)
    if judged is None:
        raise ValueError(f"{name} must be a non-negative integer")
    return judged


def cache_timestamp_or_none(value: Any) -> Optional[float]:
    """Finite non-negative epoch seconds or None."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    parsed = float(value)
    if not math.isfinite(parsed) or parsed < 0:
        return None
    return parsed


def cache_tags_or_none(value: Any) -> Optional[List[str]]:
    """List of text tags or None (a bare string is not a tag list)."""
    if not isinstance(value, (list, tuple)):
        return None
    if not all(isinstance(tag, str) for tag in value):
        return None
    return list(value)


def cache_dir_or_raise(value: Any) -> str:
    """Filesystem directory path text or ValueError (no echo)."""
    if isinstance(value, (str, os.PathLike)):
        text = os.fspath(value)
        if isinstance(text, str) and text:
            return text
    raise ValueError("cache directory must be a path")


def batch_keys_or_raise(value: Any) -> List[str]:
    """Real sequence of text keys; a bare string is not a key list."""
    if not isinstance(value, (list, tuple)):
        raise ValueError("keys must be a list of text cache keys")
    return [cache_key_or_raise(key) for key in value]


def redis_flag(value: Any) -> bool:
    """Redis exists/delete reply: True or positive count only.

    ``"false"``/containers/None read False, never truthy-True.
    """
    if value is True:
        return True
    count = cache_count_or_none(value)
    return count is not None and count > 0


def redis_keys_or_empty(value: Any) -> List[Any]:
    """Real sequence of text/bytes keys, else empty.

    A bare string is one pattern, not a key list: deleting it per
    character is the failure this prevents.
    """
    if not isinstance(value, (list, tuple, set, frozenset)):
        return []
    return [key for key in value if isinstance(key, (str, bytes))]
