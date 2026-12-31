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
from typing import Any, Dict
from src.common.failure_value import failure_space_or_none as _failure_space_or_none
judged_sizing_space = _failure_space_or_none
from src.common.failure_value import failure_method_or_none as _failure_method_or_none
judged_sizing_method = _failure_method_or_none
from src.common.failure_value import failure_params_judged as _failure_params_judged
judged_sizing_params = _failure_params_judged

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


def sizing_error_parts(error: Any) -> Dict[str, Any]:
    from src.common.failure_value import fallback_error_parts
    return fallback_error_parts(error, 'sizing estimate core refused')


def judged_sizing_outcome(result: Any) -> Dict[str, Any]:
    """Judged sizing verdict; tampered shapes fail closed.

    Only a real mapping with finite non-negative real numbers
    (bool/string/container/NaN/inf/negative refuse) and a real
    bool bottleneck flag crosses; never a fabricated projection.
    """
    if type(result) is not dict:
        raise ValueError("invalid sizing estimate verdict")
    out: Dict[str, Any] = {}
    for key in _NUM_KEYS:
        value = result.get(key)
        if type(value) not in (int, float):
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
