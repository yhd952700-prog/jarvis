"""Threshold shape judgement sole authority
(threshold-check 20261227).

Residual dual-engine anomaly-thresholds adapter surfaces
took tampered shapes straight through: a container space
stringified (secret fields included) into the IPC
envelope, a huge space rode, an unhashable method crashed
``build_request``, an unknown method echoed, bare-string
params crashed, secret-named params rode into the
request, non-mapping responses/errors crashed
``unwrap_response`` while container error name/message
rode repr into the raised error, transport/sidecar
exceptions echoed raw text, a garbage envelope reached
the sidecar call construction, a non-mapping sidecar
outcome crashed, and ``judge_anomalies`` crashed on
tampered spend/task/load rows and tampered verdicts
(non-mapping verdict, container threshold, out-of-range
flagged indices, bool counts, container error message
echo). Garbage now fails closed; judgement delegates to
``failure_value`` (params cleaning drops secret-named
keys; true typed facts -- numeric fact parts, percentile
outcomes, counts, thresholds, indices -- survive).
Alert-rule adapter (rule-check), monitor thresholds
(monitor-check) and the TS anomaly-thresholds core
(verdict authority) are not redone.
"""
from __future__ import annotations

import math
import re
from collections.abc import Mapping
from typing import Any, Dict, List, Optional

__all__ = [
    "judged_threshold_method",
    "judged_threshold_params",
    "judged_threshold_space",
    "threshold_count_or_none",
    "threshold_error_parts",
    "threshold_indices_or_none",
    "threshold_number_or_none",
    "threshold_rows_or_none",
    "threshold_status_or_none",
    "threshold_text_or_none",
    "threshold_verdict_or_none",
]

_MAX_COUNT = 1_000_000_000
_DECIMAL_TEXT = re.compile(r"-?(?:0|[1-9]\d*)(?:\.\d+)?(?:[eE][+-]?\d+)?")


def judged_threshold_space(value: Any) -> Optional[str]:
    """Bounded single-token envelope Space; garbage reads None."""
    from src.common.failure_value import failure_space_or_none

    return failure_space_or_none(value)


def judged_threshold_method(value: Any, methods: Any) -> Optional[str]:
    from src.common.failure_value import failure_method_or_none

    return failure_method_or_none(value, methods)


def judged_threshold_params(value: Any) -> Optional[Dict[str, Any]]:
    """Real mapping params, secret-named keys dropped; else None."""
    from src.common.failure_value import failure_params_or_none

    return failure_params_or_none(value)


def threshold_error_parts(error: Any) -> Dict[str, Any]:
    """Judged error parts; neutral message carries the core label."""
    from src.common.failure_value import failure_error_parts

    parts = failure_error_parts(error)
    if parts["message"] == "model failure core refused":
        parts["message"] = "anomaly thresholds core refused"
    return parts


def threshold_verdict_or_none(value: Any) -> Optional[Dict[str, Any]]:
    """Real mapping verdict only; garbage reads None."""
    if not isinstance(value, Mapping):
        return None
    return dict(value)


def threshold_count_or_none(value: Any) -> Optional[int]:
    """Real non-bool bounded count only; garbage reads None."""
    if isinstance(value, bool) or not isinstance(value, int):
        return None
    if value < 0 or value > _MAX_COUNT:
        return None
    return value


def threshold_number_or_none(value: Any) -> Optional[float]:
    """None or a finite real number; garbage reads None.

    The TS core verdicts carry roundDecimal text (``"3.7"``),
    so a strict bounded decimal string is the real shape;
    anything else textual (nan/inf/underscore/space/container)
    reads None. Callers that must distinguish a judged
    ``None`` from garbage check the raw value is ``None`` first.
    """
    if value is None:
        return None
    if isinstance(value, str):
        # roundDecimal expands huge finite doubles in full
        # (~310 chars); cap stays bounded above that.
        if len(value) > 512 or not _DECIMAL_TEXT.fullmatch(value):
            return None
        value = float(value)
    if isinstance(value, bool) \
            or not isinstance(value, (int, float)):
        return None
    number = float(value)
    return number if math.isfinite(number) else None


def threshold_indices_or_none(
        value: Any, upper: int) -> Optional[List[int]]:
    """Real index list within ``range(upper)``; else None."""
    if not isinstance(value, (list, tuple)) or len(value) > upper:
        return None
    indices: List[int] = []
    for item in value:
        if isinstance(item, bool) or not isinstance(item, int) \
                or item < 0 or item >= upper:
            return None
        indices.append(item)
    return indices


def threshold_rows_or_none(value: Any) -> Optional[List[Dict[str, Any]]]:
    """Real list/tuple of mapping rows; a bare string or a
    non-mapping row is garbage and reads None (never
    char-split, one bad row never silently passes)."""
    if not isinstance(value, (list, tuple)):
        return None
    rows: List[Dict[str, Any]] = []
    for row in value:
        if not isinstance(row, Mapping):
            return None
        rows.append(dict(row))
    return rows


def threshold_text_or_none(value: Any,
                           limit: int = 200) -> Optional[str]:
    """Bounded single-line real text only; garbage reads None."""
    from src.common.failure_value import failure_text_or_empty

    return failure_text_or_empty(value, limit) or None


def threshold_status_or_none(value: Any,
                             allowed: Any) -> Optional[str]:
    """Bounded status label within the allowed set; else None."""
    text = threshold_text_or_none(value, 64)
    if text is None:
        return None
    try:
        return text if text in allowed else None
    except TypeError:
        return None
