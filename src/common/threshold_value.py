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
from src.common.policy_value import int_in_range_or_none

import re
from typing import Any, Dict, List, Optional
from src.common.policy_value import mapping_verdict_or_none
from src.common.policy_value import finite_number_or_none as _finite_number_or_none
from src.common.failure_value import failure_space_or_none as _failure_space_or_none
judged_threshold_space = _failure_space_or_none
from src.common.failure_value import failure_method_or_none as _failure_method_or_none
judged_threshold_method = _failure_method_or_none
from src.common.failure_value import failure_params_judged as _failure_params_judged
judged_threshold_params = _failure_params_judged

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


def threshold_error_parts(error: Any) -> Dict[str, Any]:
    """Judged error parts; neutral message carries the core label."""
    from src.common.failure_value import fallback_error_parts
    return fallback_error_parts(error, 'anomaly thresholds core refused')


threshold_verdict_or_none = mapping_verdict_or_none  # sole authority (ci-other-cluster-a18)


def threshold_count_or_none(value: Any) -> Optional[int]:
    """Real non-bool bounded count only; garbage reads None."""
    return int_in_range_or_none(value, 0, _MAX_COUNT)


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
    return _finite_number_or_none(value)


def threshold_indices_or_none(
        value: Any, upper: int) -> Optional[List[int]]:
    """Real index list within ``range(upper)``; else None."""
    if type(value) not in (list, tuple) or len(value) > upper:
        return None
    indices: List[int] = []
    for item in value:
        if type(item) is not int \
                or item < 0 or item >= upper:
            return None
        indices.append(item)
    return indices


def threshold_rows_or_none(value: Any) -> Optional[List[Dict[str, Any]]]:
    """Real list/tuple of mapping rows; a bare string or a
    non-mapping row is garbage and reads None (never
    char-split, one bad row never silently passes)."""
    if type(value) not in (list, tuple):
        return None
    rows: List[Dict[str, Any]] = []
    for row in value:
        if type(row) is not dict:
            return None
        rows.append(dict(row))
    return rows


def threshold_text_or_none(value: Any,
                           limit: int = 200) -> Optional[str]:
    """Bounded single-line real text only; garbage reads None."""
    if type(limit) is not int:
        return None
    from src.common.failure_value import failure_text_or_empty

    return failure_text_or_empty(value, limit) or None


def threshold_status_or_none(value: Any,
                             allowed: Any) -> Optional[str]:
    """Bounded status label within the allowed set; else None."""
    text = threshold_text_or_none(value, 64)
    if text is None:
        return None
    from src.common.policy_value import exact_str_member
    return text if exact_str_member(text, allowed) else None
