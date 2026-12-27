"""Outcome shape judgement sole authority (outcome-check 20261227).

Aggregate-result contract shapes may be garbage: a container
space/method/params must never ride (repr, secret fields included)
into the IPC envelope, an unhashable method must never crash the
build, and a container error must never echo back. Judgement
delegates to failure_value; no second copy of the rules.
"""
from __future__ import annotations

from typing import Any, Optional

__all__ = ["judged_outcome_space", "judged_outcome_method",
           "judged_outcome_params", "outcome_error_parts"]


def judged_outcome_space(value: Any) -> Optional[str]:
    """Bounded single-token envelope Space; garbage reads None."""
    from src.common.failure_value import failure_space_or_none
    return failure_space_or_none(value)


def judged_outcome_method(value: Any, methods: Any) -> Optional[str]:
    from src.common.failure_value import failure_method_or_none
    return failure_method_or_none(value, methods)


def judged_outcome_params(value: Any) -> Optional[dict]:
    """Real mapping params, secret-named keys dropped; else None."""
    from src.common.failure_value import failure_params_or_none
    return failure_params_or_none(value)


def outcome_error_parts(error: Any) -> dict:
    from src.common.failure_value import failure_error_parts
    parts = failure_error_parts(error)
    if parts["message"] == "model failure core refused":
        parts["message"] = "aggregate result core refused"
    return parts
