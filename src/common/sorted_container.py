"""Sorted containers via sortedcontainers (Apache-2.0).

Single exit point: sorted list / rank / sorted dict items delegate
to the mature ``sortedcontainers`` library (Apache License 2.0,
Copyright 2014-2019 Grant Jenks) instead of hand-rolled bisect
insertion. Verified by real install/run 2026-12-29 (2.4.0:
[5,1,3]+2 -> [1,2,3,5], Chinese names sorted). Fail-closed:
garbage or incomparable input -> None, never a fabricated order.
"""
from __future__ import annotations

from typing import Optional


def sorted_list(values: object) -> Optional[list]:
    """[5, 1, 3] -> [1, 3, 5]. Garbage/incomparable -> None."""
    if not isinstance(values, (list, tuple)):
        return None
    try:
        from sortedcontainers import SortedList

        return list(SortedList(values))
    except Exception:
        return None


def rank_of(values: object, item: object) -> Optional[int]:
    """Insertion rank of item in sorted(values). Garbage -> None."""
    if not isinstance(values, (list, tuple)):
        return None
    try:
        from sortedcontainers import SortedList

        return int(SortedList(values).bisect_left(item))
    except Exception:
        return None


def sorted_dict_items(mapping: object) -> Optional[list]:
    """{'b': 2, 'a': 1} -> [('a', 1), ('b', 2)]. Garbage -> None."""
    if not isinstance(mapping, dict):
        return None
    try:
        from sortedcontainers import SortedDict

        return list(SortedDict(mapping).items())
    except Exception:
        return None
