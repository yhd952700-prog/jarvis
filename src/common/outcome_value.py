"""Outcome shape judgement sole authority (outcome-check 20261227).

Aggregate-result contract shapes may be garbage: a container
space/method/params must never ride (repr, secret fields included)
into the IPC envelope, an unhashable method must never crash the
build, and a container error must never echo back. Judgement
delegates to failure_value; no second copy of the rules.
"""
from __future__ import annotations

from typing import Any
from src.common.failure_value import failure_space_or_none as _failure_space_or_none
judged_outcome_space = _failure_space_or_none
from src.common.failure_value import failure_method_or_none as _failure_method_or_none
judged_outcome_method = _failure_method_or_none
from src.common.failure_value import failure_params_judged as _failure_params_judged
judged_outcome_params = _failure_params_judged

__all__ = ["judged_outcome_space", "judged_outcome_method",
           "judged_outcome_params", "outcome_error_parts"]


def outcome_error_parts(error: Any) -> dict:
    from src.common.failure_value import fallback_error_parts
    return fallback_error_parts(error, 'aggregate result core refused')


# companyos-audit 20261229: outcome close judgement (ELv2 design
# learned, no code copied). An outcome closes only when a verifier
# separate from the worker confirms done against a stated
# definition of done with evidence; self-verify never closes.


def _token(value):
    if type(value) is not str:
        return None
    if not value or len(value) > 128 or any(c.isspace() for c in value):
        return None
    return value


def _bounded_text(value, limit=500):
    if type(value) is not str or not value.strip():
        return None
    if len(value) > limit or any(ord(c) < 32 for c in value):
        return None
    return value


def judged_outcome_close(worker, verifier, definition, evidence, verdict):
    w, v = _token(worker), _token(verifier)
    if w is None or v is None or type(verdict) is not str \
            or type(verdict) is not str or verdict not in ("done", "not_done"):
        return None
    if definition is not None and type(definition) is not str:
        return None
    if evidence is not None and type(evidence) is not str:
        return None
    if w == v:
        return "refuse_self_verify"
    if _bounded_text(definition) is None:
        return "refuse_no_definition"
    if _token(evidence) is None:
        return "refuse_no_evidence"
    if verdict != "done":
        return "hold_not_done"
    return "close"


def outcome_may_close(verdict):
    return type(verdict) is str and verdict == "close"
