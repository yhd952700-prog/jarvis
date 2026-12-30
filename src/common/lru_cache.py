"""In-memory LRU cache single exit, backed by cachetools.

cachetools (MIT, locked 8.0.5, declared in pyproject) is the sole
authority for in-memory LRU ordering/eviction; callers must not
hand-roll dict-plus-order-list LRU tables or import cachetools
elsewhere. On-disk caching stays diskcache (src/common/disk_cache),
rate counting stays limits -- different jobs, no dual authority.
Declared and locked for a long time but src/ had zero import of it
and no daily entry; wiring150 lands this exit plus the text-tools
``lru-cache-check`` entry (real-backend cutover still owed).

Fail-closed: capacity must be a bounded int (bool rejected), keys
bounded non-empty single-line text; garbage returns None, never
raises. Missing library raises ImportError upstream (honest 503),
never a hand-rolled fallback.
"""
from __future__ import annotations

from typing import Any, Dict, List, Optional, Sequence

_MAX_CAPACITY = 1000
_MAX_KEYS = 10000
_MAX_KEY_LEN = 512

__all__ = ["simulate_lru"]


def simulate_lru(keys: Sequence[Any],
                 capacity: Any) -> Optional[Dict[str, Any]]:
    """Replay key accesses on an isolated LRU cache.

    Returns hits/misses/evicted/final_keys (LRU to MRU), or None
    on any invalid shape. Touches no real cache.
    """
    if isinstance(capacity, bool) or not isinstance(capacity, int):
        return None
    if capacity < 1 or capacity > _MAX_CAPACITY:
        return None
    if isinstance(keys, (str, bytes)) or not keys:
        return None
    if len(keys) > _MAX_KEYS:
        return None
    cleaned: List[str] = []
    for key in keys:
        if not isinstance(key, str):
            return None
        key = key.strip()
        if not key or len(key) > _MAX_KEY_LEN:
            return None
        if any(ord(ch) < 32 or ord(ch) == 127 for ch in key):
            return None
        cleaned.append(key)

    import cachetools

    cache: Any = cachetools.LRUCache(maxsize=capacity)
    hits = misses = 0
    evicted: List[str] = []
    last_access: Dict[str, int] = {}
    for step, key in enumerate(cleaned):
        last_access[key] = step
        if key in cache:
            hits += 1
            _ = cache[key]  # refresh recency, eviction is cachetools'
        else:
            misses += 1
            before = set(cache.keys())
            cache[key] = True
            # cachetools keys() is insertion order, not LRU order:
            # read the evicted key from the key-set diff instead.
            evicted.extend(sorted(before - set(cache.keys())))
    final_keys = sorted(cache.keys(),
                        key=lambda k: last_access[k])
    return {"capacity": capacity, "sequence": cleaned,
            "hits": hits, "misses": misses, "evicted": evicted,
            "final_keys": final_keys}
