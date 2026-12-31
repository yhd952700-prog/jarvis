"""Human-readable size/time formatting via humanize (MIT).

Single exit point: display formatting delegates to the mature
``humanize`` library (python-humanize, MIT, Copyright (c) 2010-2020
Jason Moiron and Contributors) instead of hand-rolled KB/MB/ago
arithmetic.  Verified by real install/run 2026-12-29 (4.17.0,
zh_CN locale).  Fail-closed: missing library or bad input -> None,
never a fabricated string.
"""
from __future__ import annotations

import datetime
from typing import Optional, Union


def _humanize():
    try:
        import humanize
    except Exception:
        return None
    try:
        humanize.activate("zh_CN")
    except Exception:
        pass
    return humanize


def human_size(num_bytes: Union[int, float]) -> Optional[str]:
    """Bytes -> '13.1 MiB'.  Bool/garbage/negative -> None."""
    if isinstance(num_bytes, bool) or not isinstance(num_bytes, (int, float)):
        return None
    if num_bytes < 0:
        return None
    lib = _humanize()
    if lib is None:
        return None
    return lib.naturalsize(num_bytes, binary=True)


def human_ago(moment: datetime.datetime) -> Optional[str]:
    """Datetime -> '3小时之前' (zh_CN).  Garbage -> None."""
    if not isinstance(moment, datetime.datetime):
        return None
    lib = _humanize()
    if lib is None:
        return None
    return lib.naturaltime(moment)
