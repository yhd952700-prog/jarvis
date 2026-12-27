"""Daily shape judgement sole authority (daily-check 20261227).

Daily-brief / daily-run / morning-briefing dual-engine contract
residuals took tampered shapes straight through: a container
space stringified (secret fields included) into the IPC
envelope, an unhashable method crashed ``build_request``,
unknown methods echoed, bare-string params crashed, secret
params rode, non-mapping responses/errors crashed
``unwrap_response`` while container error name/message and
refusal params rode repr, transport/sidecar exceptions echoed
raw, garbage envelopes rode IPC and a non-mapping sidecar
outcome crashed. Judgement delegates to ``failure_value``;
garbage fails closed, nothing echoes. Daily-summary
(summary-check-b) is not redone.
"""
from __future__ import annotations

from typing import Any, Optional

__all__ = [
    "daily_error_parts",
    "judged_daily_method",
    "judged_daily_params",
    "judged_daily_space",
]


def judged_daily_space(value: Any) -> Optional[str]:
    """Bounded single-token envelope Space; garbage reads None."""
    from src.common.failure_value import failure_space_or_none
    return failure_space_or_none(value)


def judged_daily_method(value: Any, methods: Any) -> Optional[str]:
    from src.common.failure_value import failure_method_or_none
    return failure_method_or_none(value, methods)


def judged_daily_params(value: Any) -> Optional[dict]:
    """Real mapping params, secret-named keys dropped; else None."""
    from src.common.failure_value import failure_params_or_none
    return failure_params_or_none(value)


def daily_error_parts(error: Any, label: str) -> dict:
    """Judged error parts; neutral message carries the core label."""
    from src.common.failure_value import failure_error_parts
    parts = failure_error_parts(error)
    if parts["message"] == "model failure core refused":
        parts["message"] = f"{label} core refused"
    return parts
