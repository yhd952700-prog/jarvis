"""Counter shape sole authority (counter-check 20261227).

Residual counter surfaces after metrics/gauge-check: reliability
Counter finite increments could overflow to ``+Inf`` exposition,
employee monotonic-counter merge crashed on NaN/inf disk/memory
values (conversion sat outside the try) and on container agent ids,
and the audit-failure counter -- documented never-raises -- raised
on garbage ``affected_writes``, char-split bare-string callers, and
allocated unbounded descriptor lists. Judgement only; storage stays
with prometheus_client / the employee document / the audit kernel.
Finite-number judgement delegates to gauge_value.
"""
from __future__ import annotations

import math
from typing import Any, Dict, List, Optional

from src.common import gauge_value as _gv

#: Descriptor ceiling for one audit-failure batch: beyond this the
#: count still advances by the cap, never an unbounded allocation.
MAX_FAILURE_BATCH = 10000


def increment(value: Any, what: str = "counter increment") -> float:
    """Counter inc amount: finite and non-negative only."""
    return _gv.delta(value, what)


def stepped(current: Any, amount: float) -> float:
    """Current + amount; overflow rejected before the counter moves."""
    return _gv.stepped(current, amount, 1, "counter increment")


def judged_count(value: Any) -> Optional[float]:
    """Finite non-negative real count, or None for garbage.

    Bool/str/container/NaN/inf/negative are garbage, never coerced.
    """
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    number = float(value)
    return number if math.isfinite(number) and number >= 0 else None


def count_or_zero(value: Any) -> float:
    judged = judged_count(value)
    return judged if judged is not None else 0.0


def merged_counter(memory: Any, baseline: Any, disk: Any,
                   *, as_float: bool = False) -> Any:
    """``disk + (memory - baseline)`` with every component judged.

    Garbage memory keeps the disk count (never loses concurrent
    increments); garbage disk keeps memory; garbage baseline means
    no trustworthy delta, so the monotonic max wins. Result is
    clamped non-negative; NaN/inf can never ride into the document.
    """
    mem = judged_count(memory)
    base = judged_count(baseline)
    dsk = judged_count(disk)
    if mem is None:
        result = dsk if dsk is not None else 0.0
    elif dsk is None:
        result = mem
    elif base is None:
        result = max(mem, dsk)
    else:
        result = dsk + (mem - base)
    if not math.isfinite(result) or result < 0:
        result = max(0.0, dsk if dsk is not None else 0.0) \
            if not math.isfinite(result) else 0.0
    return float(result) if as_float else int(result)


def agent_id_or_none(value: Any) -> Optional[str]:
    """Bounded non-empty text id; container ids never hash-crash."""
    if not isinstance(value, str):
        return None
    text = value.strip()
    return text if text and len(text) <= 256 else None


def failure_descriptors(callers: Any,
                        affected_writes: Any) -> List[Dict[str, Any]]:
    """Audit-failure descriptors, judged and bounded.

    A list/tuple of dicts counts one per dict (garbage entries drop,
    bare strings never char-split); anything else falls back to
    ``affected_writes`` empty descriptors -- garbage reads 1, the
    batch is capped, and this never raises.
    """
    if isinstance(callers, (list, tuple)):
        descriptors = [dict(c) for c in callers[:MAX_FAILURE_BATCH]
                       if isinstance(c, dict)]
        if descriptors:
            return descriptors
    count = judged_count(affected_writes)
    n = int(count) if count is not None else 1
    return [{} for _ in range(max(1, min(n, MAX_FAILURE_BATCH)))]


def total_or_zero(value: Any) -> int:
    """Stored counter total: real non-negative int, else 0."""
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        return 0
    return value
