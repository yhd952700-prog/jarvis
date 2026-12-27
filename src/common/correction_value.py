"""Correction shape judgement sole authority (correction-check).

Residual dual-engine correction surfaces (``intel.correction``
and ``correction.rules`` adapters) took tampered shapes
straight through: a container space stringified (secret
fields included) into the IPC envelope, a huge/space-bearing
space rode, an unhashable method crashed ``build_request``,
an unknown method echoed, bare-string params crashed,
secret-named params rode into the request, non-mapping
responses/errors crashed ``unwrap_response`` while container
error name/message rode repr into the raised error and
refusal params kept secret keys, transport/sidecar
exceptions echoed raw text, a garbage envelope touched the
sidecar, a non-mapping outcome crashed, and ``judge()``
bare-``dict()``ed params. Garbage now fails closed: only
bounded real text, real mappings and judged params cross;
nothing echoes. Judgement delegates to ``failure_value``
(params cleaning drops secret-named keys; true typed facts
-- booleans, counts, indices, phase labels -- survive).
Correction-rules shape judgement (rule-check) and the
experience ledger (experience-check) are not redone; the
TS cores stay the verdict authority.
"""
from __future__ import annotations

from typing import Any, Optional

__all__ = [
    "correction_error_parts",
    "judged_correction_method",
    "judged_correction_params",
    "judged_correction_space",
]


def judged_correction_space(value: Any) -> Optional[str]:
    """Bounded single-token envelope Space; garbage reads None."""
    from src.common.failure_value import failure_space_or_none
    return failure_space_or_none(value)


def judged_correction_method(value: Any, methods: Any) -> Optional[str]:
    from src.common.failure_value import failure_method_or_none
    return failure_method_or_none(value, methods)


def judged_correction_params(value: Any) -> Optional[dict]:
    """Real mapping params, secret-named keys dropped; else None."""
    from src.common.failure_value import failure_params_or_none
    return failure_params_or_none(value)


def correction_error_parts(error: Any, label: str) -> dict:
    """Judged error parts; neutral message carries the core label."""
    from src.common.failure_value import failure_error_parts
    parts = failure_error_parts(error)
    if parts["message"] == "model failure core refused":
        parts["message"] = f"{label} core refused"
    return parts
