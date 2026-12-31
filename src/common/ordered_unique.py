"""Order-preserving unique sequences via ordered-set (MIT).

Single exit point: ordered deduplication delegates to the mature
``ordered-set`` library (MIT, Copyright (c) 2012-2022 Elia Robyn
Lake) instead of hand-written dict.fromkeys/set juggling at call
sites. Added 2026-12-30 patrol takeover77; verified by real
install/run (4.1.0 isolated target, MIT-LICENSE sdist read). The
package was already transitive in uv.lock; this promotes it to a
direct dependency with one authority.
Fail-closed pitfalls measured upstream and blocked here: bool/int/
float collide silently (True==1==1.0), a str input splits into
characters, unhashable items raise. Only list/tuple of str/int
scalars (bool excluded, no mixed-type collisions) dedupe; anything
else -> None.
"""
from __future__ import annotations

_MAX_ITEMS = 10000


def _lib():
    try:
        from ordered_set import OrderedSet
    except Exception:
        return None
    return OrderedSet


def ordered_unique(source: object):
    """Deduped list preserving first-seen order; None on garbage."""
    if type(source) not in (list, tuple) or len(source) > _MAX_ITEMS:
        return None
    kinds = set()
    for item in source:
        if type(item) not in (str, int):  # bool is not int here: type() exact
            return None
        kinds.add(type(item))
    if len(kinds) > 1:
        return None
    cls = _lib()
    if cls is None:
        return None
    try:
        return list(cls(source))
    except Exception:
        return None


def ordered_index(source: object, item: object):
    """Index of item in the deduped order; None if absent/garbage."""
    unique = ordered_unique(source)
    if unique is None or type(item) not in (str, int):
        return None
    cls = _lib()
    if cls is None:
        return None
    ordered = cls(unique)
    return ordered.index(item) if item in ordered else None
