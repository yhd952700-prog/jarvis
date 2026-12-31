"""Persistent disk cache via diskcache (Apache-2.0).

Single exit point: on-disk key/value caching delegates to the mature
``diskcache`` library (Apache-2.0, Copyright 2016-2022 Grant Jenks)
instead of hand-written sqlite cache tables at call sites. Added
2026-12-30 patrol takeover83; verified by real install/run (5.6.3
isolated target, LICENSE read). In-memory caching stays cachetools,
cache shape judgement stays cache_value -- different jobs.

Fail-closed pitfalls measured upstream and blocked here: the default
Disk pickles values (arbitrary-object deserialization surface), so
this exit forces JSONDisk and JSON-shaped values only; NaN/Infinity
are silently stored as invalid JSON tokens, so non-finite floats are
refused anywhere in the value; negative/bool expire is silently
accepted, so expire must be a positive bounded number or None.
Keys are bounded text; garbage returns None/False, never raises.
Daily entry landed patrol-entry-wiring3: text-tools
``disk-cache-check`` round-trips pasted JSON through a temporary
store (real-backend cutover still owed).
"""
from __future__ import annotations

import contextlib
import json
import math

_MAX_KEY_LEN = 512
_MAX_VALUE_BYTES = 1_000_000
_MAX_EXPIRE = 31_536_000  # one year
_SIZE_LIMIT = 64 * 1024 * 1024


def _json_shaped(value: object, depth: int = 0) -> bool:
    if depth > 32:
        return False
    if value is None or type(value) in (str, bool, int):
        return True
    if type(value) is float:
        return math.isfinite(value)
    if type(value) is list:
        return len(value) <= 10_000 and all(
            _json_shaped(v, depth + 1) for v in value)
    if type(value) is dict:
        return len(value) <= 10_000 and all(
            type(k) is str and _json_shaped(v, depth + 1)
            for k, v in value.items())
    return False


class DiskCacheStore:
    """JSON-only persistent cache; construct via __new__ gate.

    Returns None (not an instance) on a garbage directory.
    """

    def __new__(cls, directory: object):
        if type(directory) is not str or not directory.strip():
            return None
        try:
            import diskcache
        except Exception:
            return None
        try:
            cache = diskcache.Cache(
                directory, disk=diskcache.JSONDisk,
                size_limit=_SIZE_LIMIT)
        except Exception:
            return None
        self = super().__new__(cls)
        self._cache = cache
        return self

    def __init__(self, directory: object) -> None:
        pass

    @staticmethod
    def _key_ok(key: object) -> bool:
        return type(key) is str and 0 < len(key) <= _MAX_KEY_LEN

    def set(self, key: object, value: object,
            expire_seconds: object = None) -> bool:
        if not self._key_ok(key) or not _json_shaped(value):
            return False
        if expire_seconds is not None:
            if type(expire_seconds) not in (int, float):
                return False
            if not math.isfinite(expire_seconds) or not (
                    0 < expire_seconds <= _MAX_EXPIRE):
                return False
        try:
            if len(json.dumps(value)) > _MAX_VALUE_BYTES:
                return False
            return bool(self._cache.set(
                key, value, expire=expire_seconds))
        except Exception:
            return False

    def get(self, key: object):
        if not self._key_ok(key):
            return None
        try:
            return self._cache.get(key)
        except Exception:
            return None

    def delete(self, key: object) -> bool:
        if not self._key_ok(key):
            return False
        try:
            return bool(self._cache.delete(key))
        except Exception:
            return False

    def close(self) -> None:
        with contextlib.suppress(Exception):
            self._cache.close()
