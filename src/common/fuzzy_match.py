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
    return float(fuzz.ratio(a, b))


def best_match(
    query: str,
    choices: Iterable[str],
    score_cutoff: float = 0.0,
) -> Optional[Tuple[str, float]]:
    """Closest choice as (choice, score), or None below cutoff/garbage."""
    if not isinstance(query, str) or not query:
        return None
    if isinstance(score_cutoff, bool) or not isinstance(
        score_cutoff, (int, float)
    ):
        return None
    try:
        pool = [c for c in choices if isinstance(c, str)]
    except TypeError:
        return None
    if not pool:
        return None
    lib = _rapidfuzz()
    if lib is None:
        return None
    _, process = lib
    hit = process.extractOne(query, pool, score_cutoff=float(score_cutoff))
    if hit is None:
        return None
    return hit[0], float(hit[1])
