"""Sizing shape judgement sole authority (sizing-check 2026-12-27).

Residual sizing-estimate surfaces took tampered shapes straight
through: a container space stringified (secret fields included)
into the IPC envelope, a huge space rode, an unhashable method
crashed ``build_request``, an unknown method echoed, bare-string
params crashed, secret-named params rode into the request,
non-mapping responses/errors crashed ``unwrap_response`` while
container error name/message rode repr into the raised error,
transport/sidecar exceptions echoed raw text, a non-mapping
sidecar outcome crashed, and the benchmark adapter crashed on a
non-mapping/missing-key verdict while accepting negative
projection numbers and a string bottleneck flag read as False
(hiding a bottleneck). Garbage now fails closed; nothing echoes.
Envelope/method/params/error judgement delegates to
``failure_value``. Byte caps (size-sweep), sizing counts
(eval_value) and the TS sizing judgement are not redone.
"""
from __future__ import annotations

import math
from collections.abc import Mapping
from typing import Any, Dict, Optional

__all__ = [
    "judged_sizing_method",
    "judged_sizing_outcome",
    "judged_sizing_params",
    "judged_sizing_space",
    "sizing_error_parts",
]

_NUM_KEYS = (
    "total_events",
    "storage_bytes",
    "storage_bytes_with_overhead",
    "sustained_events_per_sec",
    "usable_ceiling_events_per_sec",
)


def judged_sizing_space(value: Any) -> Optional[str]:
    """Bounded single-token envelope Space; garbage reads None."""
    from src.common.failure_value import failure_space_or_none

    return failure_space_or_none(value)


def judged_sizing_method(value: Any, methods: Any) -> Optional[str]:
    from src.common.failure_value import failure_method_or_none

    return failure_method_or_none(value, methods)


def judged_sizing_params(value: Any) -> Optional[Dict[str, Any]]:
    """Real mapping params, secret-named keys dropped; else None."""
    from src.common.failure_value import failure_params_or_none

    return failure_params_or_none(value)


def sizing_error_parts(error: Any) -> Dict[str, Any]:
    from src.common.failure_value import failure_error_parts

    parts = failure_error_parts(error)
    if parts["message"] == "model failure core refused":
        parts["message"] = "sizing estimate core refused"
    return parts


def judged_sizing_outcome(result: Any) -> Dict[str, Any]:
    """Judged sizing verdict; tampered shapes fail closed.

    Only a real mapping with finite non-negative real numbers
    (bool/string/container/NaN/inf/negative refuse) and a real
    bool bottleneck flag crosses; never a fabricated projection.
    """
    if not isinstance(result, Mapping):
        raise ValueError("invalid sizing estimate verdict")
    out: Dict[str, Any] = {}
    for key in _NUM_KEYS:
        value = result.get(key)
        if isinstance(value, bool) \
                or not isinstance(value, (int, float)):
            raise ValueError("invalid sizing estimate verdict")
        number = float(value)
        if not math.isfinite(number) or number < 0:
            raise ValueError("invalid sizing estimate verdict")
        out[key] = number
    bottleneck = result.get("single_writer_bottleneck")
    if not isinstance(bottleneck, bool):
        raise ValueError("invalid sizing estimate verdict")
    out["single_writer_bottleneck"] = bottleneck
    return out
