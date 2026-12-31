"""Fuzzy string matching via RapidFuzz (MIT).

Single exit point: similarity / best-match search delegates to the
mature ``rapidfuzz`` library (MIT, Copyright (c) 2020-present Max
Bachmann, Copyright (c) 2011 Adam Cohen) instead of hand-rolled
edit-distance arithmetic.  Verified by real install/run 2026-12-29
(4.0.1, isolated venv).  Fail-closed: missing library or garbage
input -> None, never a fabricated score.
"""
from __future__ import annotations

from typing import Iterable, Optional, Tuple


def _rapidfuzz():
    try:
        from rapidfuzz import fuzz, process
    except Exception:
        return None
    return fuzz, process


def similarity(a: str, b: str) -> Optional[float]:
    """0-100 similarity score.  Garbage -> None."""
    if not isinstance(a, str) or not isinstance(b, str):
        return None
    lib = _rapidfuzz()
    if lib is None:
        return None
    fuzz, _ = lib
    # Exact copies (ci-check-cluster-a28): str-subclass hooks
    # never run inside the library.
    return float(fuzz.ratio(str.__getitem__(a, slice(None)),
                            str.__getitem__(b, slice(None))))


def best_match(
    query: str,
    choices: Iterable[str],
    score_cutoff: float = 0.0,
) -> Optional[Tuple[str, float]]:
    """Closest choice as (choice, score), or None below cutoff/garbage."""
    if not isinstance(query, str) or not query:
        return None
    if type(score_cutoff) not in (int, float):
        return None
    try:
        cutoff = float(score_cutoff)
    except (OverflowError, ValueError):
        return None
    if cutoff != cutoff or cutoff in (float("inf"), float("-inf")):
        return None
    # Bounded scan (ci-check-cluster-a28): an unbounded/infinite
    # choices iterable was materialised whole before the cap
    # (hang/MemoryError), an evil __iter__ crashed out of the
    # garbage-None contract, and a bare string pooled per
    # character. Scan at most 10000, exact copies only.
    from itertools import islice

    if type(choices) is str:
        choices = [choices]
    try:
        pool = [str.__getitem__(c, slice(None))
                for c in islice(choices, 10000)
                if isinstance(c, str)]
    except Exception:
        return None
    if not pool:
        return None
    lib = _rapidfuzz()
    if lib is None:
        return None
    _, process = lib
    hit = process.extractOne(str.__getitem__(query, slice(None)),
                             pool, score_cutoff=cutoff)
    if hit is None:
        return None
    return hit[0], float(hit[1])
