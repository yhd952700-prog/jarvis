"""Storage shape judgement sole authority (storage-check 2026-12-27).

Residual storage surfaces after cache/ttl/backup batches. Probes
before fix: one bad JSON row emptied the whole store on load, a
non-serializable put stayed in memory and poisoned every later save,
entry tags were dropped on put, container keys crashed reads and
rode into entries, user dicts spoofed the in-memory TTL wrapper,
unknown backend types echoed the garbage value, repository filters
were ignored (every row returned), and stats rates went negative
or NaN.

Shape only: a storage key is text, tags are a text->text mapping, a
count is a true non-negative int, a timestamp is finite epoch
seconds, a stored value must be JSON-serializable before it enters
the store. Garbage never rides into errors or stats.
"""
from __future__ import annotations

import json
import math
import time
from typing import Any, Dict, Optional

MAX_STORAGE_COUNT = 10 ** 12


def storage_key_or_none(value: Any) -> Optional[str]:
    return value if isinstance(value, str) else None


def storage_key_or_raise(value: Any) -> str:
    key = storage_key_or_none(value)
    if key is None:
        raise ValueError("storage key must be text")
    return key


def storage_tags(value: Any) -> Dict[str, str]:
    """Text->text tags; anything else reads empty, never rides."""
    if not isinstance(value, dict):
        return {}
    return {k: v for k, v in value.items()
            if isinstance(k, str) and isinstance(v, str)}


def storage_count(value: Any) -> int:
    """True non-negative bounded count; garbage reads zero."""
    if isinstance(value, bool) or not isinstance(value, int):
        return 0
    if value < 0 or value > MAX_STORAGE_COUNT:
        return 0
    return value


def storage_timestamp(value: Any) -> float:
    """Finite non-negative epoch seconds; garbage reads now."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return time.time()
    parsed = float(value)
    if not math.isfinite(parsed) or parsed < 0:
        return time.time()
    return parsed


def storage_json_value(value: Any) -> Any:
    """Value proven JSON-serializable, or ValueError before insert.

    A value that cannot serialize must never enter the store: once
    in memory it poisons every later whole-file save.
    """
    try:
        json.dumps(value)
    except (TypeError, ValueError):
        raise ValueError("storage value must be JSON-serializable") from None
    return value


def storage_identity_or_none(value: Any) -> Optional[str]:
    """Non-empty text identity (provider/model/user/plugin) or None."""
    if not isinstance(value, str) or not value.strip():
        return None
    return value
