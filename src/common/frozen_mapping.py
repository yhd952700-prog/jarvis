"""Immutable mapping snapshots via immutabledict (MIT).

Single exit point: hashable read-only mapping snapshots delegate to
the mature ``immutabledict`` library (MIT, Copyright (c) 2020
Corentin Garcia) instead of hand-written MappingProxyType wrappers
(which are unhashable and leak the underlying dict). Added
2026-12-30 patrol takeover76; verified by real install/run
(4.3.1 isolated target).
Fail-closed pitfalls measured upstream and blocked here: nested
dict/list values stay mutable inside the frozen shell (leak),
unhashable values crash hash(), duplicate pair keys silently
overwrite, bool/int keys collide. Only str keys with scalar or
tuple-of-scalar values freeze; anything else -> None.
"""
from __future__ import annotations

_MAX_ITEMS = 10000
_SCALARS = (str, int, float, bool, type(None))


def _value_ok(value: object) -> bool:
    if type(value) in _SCALARS:
        return True
    if type(value) is tuple:
        return all(type(item) in _SCALARS for item in value)
    return False


def _lib():
    try:
        from immutabledict import immutabledict
    except Exception:
        return None
    return immutabledict


def freeze_mapping(source: object):
    """Frozen hashable snapshot of a str-keyed mapping/pairs; None on garbage."""
    if type(source) is dict:
        items = list(source.items())
    elif type(source) in (list, tuple):
        items = []
        for pair in source:
            if type(pair) not in (list, tuple) or len(pair) != 2:
                return None
            items.append((pair[0], pair[1]))
    else:
        return None
    if len(items) > _MAX_ITEMS:
        return None
    seen = set()
    for key, value in items:
        if type(key) is not str or key in seen or not _value_ok(value):
            return None
        seen.add(key)
    cls = _lib()
    if cls is None:
        return None
    try:
        frozen = cls(items)
        hash(frozen)
    except Exception:
        return None
    return frozen


def is_frozen(value: object) -> bool:
    cls = _lib()
    return cls is not None and type(value) is cls
