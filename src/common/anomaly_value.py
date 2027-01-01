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

from typing import Any, Dict
from src.common.policy_value import mapping_verdict_or_none
from src.common.failure_value import failure_space_or_none as _failure_space_or_none
from src.common.failure_value import failure_method_or_none as _failure_method_or_none
from src.common.failure_value import failure_params_judged as _failure_params_judged
judged_anomaly_space = _failure_space_or_none
judged_anomaly_method = _failure_method_or_none
judged_anomaly_params = _failure_params_judged

__all__ = [
    "anomaly_error_parts",
    "anomaly_verdict_or_none",
    "judged_anomaly_method",
    "judged_anomaly_params",
    "judged_anomaly_space",
]


def anomaly_error_parts(error: Any) -> Dict[str, Any]:
    """Judged error parts; neutral message carries the core label."""
    from src.common.failure_value import fallback_error_parts
    return fallback_error_parts(error, 'data anomaly core refused')


anomaly_verdict_or_none = mapping_verdict_or_none  # sole authority (ci-other-cluster-a18)
