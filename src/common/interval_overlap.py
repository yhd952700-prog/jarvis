"""Interval overlap queries via intervaltree (Apache-2.0).

Single exit point: overlap / point-hit queries over (begin, end, data)
intervals delegate to the mature ``intervaltree`` library (Apache
License 2.0) instead of hand-rolled pairwise comparisons. Intervals
are half-open [begin, end), matching calendar semantics. Verified by
real install/run 2026-12-29 (3.2.1). Fail-closed: garbage, reversed
or non-numeric bounds -> None, never a fabricated overlap verdict.
"""
from __future__ import annotations

import math
from typing import Optional


def _number(value: object) -> Optional[float]:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    try:
        number = float(value)
    except OverflowError:
        return None
    return number if math.isfinite(number) else None


def _tree(intervals: object):
    if not isinstance(intervals, (list, tuple)):
        return None
    try:
        from intervaltree import IntervalTree

        tree = IntervalTree()
        for item in intervals:
            if not isinstance(item, (list, tuple)) or len(item) != 3:
                return None
            begin, end, data = item
            begin_n, end_n = _number(begin), _number(end)
            if begin_n is None or end_n is None or begin_n >= end_n:
                return None
            tree.addi(begin_n, end_n, data)
        return tree
    except Exception:
        return None


def _rows(found) -> list:
    return sorted(
        ((iv.begin, iv.end, iv.data) for iv in found),
        key=lambda row: (row[0], row[1], str(row[2])),
    )


def overlapping(intervals: object, begin: object, end: object) -> Optional[list]:
    """Intervals overlapping [begin, end), sorted. Garbage -> None."""
    tree, begin_n, end_n = _tree(intervals), _number(begin), _number(end)
    if tree is None or begin_n is None or end_n is None or begin_n >= end_n:
        return None
    try:
        return _rows(tree.overlap(begin_n, end_n))
    except Exception:
        return None


def point_hits(intervals: object, point: object) -> Optional[list]:
    """Intervals covering point (half-open), sorted. Garbage -> None."""
    tree, point_n = _tree(intervals), _number(point)
    if tree is None or point_n is None:
        return None
    try:
        return _rows(tree.at(point_n))
    except Exception:
        return None


def overlaps_any(intervals: object, begin: object, end: object) -> Optional[bool]:
    """True/False overlap verdict. Garbage -> None."""
    found = overlapping(intervals, begin, end)
    return None if found is None else bool(found)
