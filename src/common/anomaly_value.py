"""Anomaly shape judgement sole authority
(anomaly-check 20261227).

Residual dual-engine data-anomaly judgement adapter
surfaces took tampered shapes straight through: a
container space stringified (secret fields included)
into the IPC envelope, a huge space rode, an unhashable
method crashed ``build_request``, an unknown method
echoed, bare-string params crashed, secret-named params
rode into the request, non-mapping responses/errors
crashed ``unwrap_response`` while container error
name/message rode repr into the raised error and refusal
params carried secret-named keys, transport/sidecar
exceptions echoed raw text, a garbage envelope reached
the sidecar call construction, a non-mapping sidecar
outcome crashed, and ``judge`` crashed on bare-string
params and returned a non-mapping verdict to a caller
that dereferences it. Garbage now fails closed;
judgement delegates to ``failure_value`` (params
cleaning drops secret-named keys; true typed facts --
phase, op class, numeric fact strings, points rows,
counts -- survive). Threshold adapter (threshold-check),
cost anomaly (cost-check), monitor thresholds
(monitor-check) and the TS data-anomaly core (verdict
authority) are not redone.
"""
from __future__ import annotations

from collections.abc import Mapping
from typing import Any, Dict, Optional

__all__ = [
    "anomaly_error_parts",
    "anomaly_verdict_or_none",
    "judged_anomaly_method",
    "judged_anomaly_params",
    "judged_anomaly_space",
]


def judged_anomaly_space(value: Any) -> Optional[str]:
    """Bounded single-token envelope Space; garbage reads None."""
    from src.common.failure_value import failure_space_or_none

    return failure_space_or_none(value)


def judged_anomaly_method(value: Any, methods: Any) -> Optional[str]:
    from src.common.failure_value import failure_method_or_none

    return failure_method_or_none(value, methods)


def judged_anomaly_params(value: Any) -> Optional[Dict[str, Any]]:
    """Real mapping params, secret-named keys dropped; else None."""
    from src.common.failure_value import failure_params_or_none

    return failure_params_or_none(value)


def anomaly_error_parts(error: Any) -> Dict[str, Any]:
    """Judged error parts; neutral message carries the core label."""
    from src.common.failure_value import failure_error_parts

    parts = failure_error_parts(error)
    if parts["message"] == "model failure core refused":
        parts["message"] = "data anomaly core refused"
    return parts


def anomaly_verdict_or_none(value: Any) -> Optional[Dict[str, Any]]:
    """Real mapping verdict only; garbage reads None."""
    if not isinstance(value, Mapping):
        return None
    return dict(value)
