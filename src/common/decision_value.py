"""Decision shape sole authority (decision-check 20261227).

Residual decision-twin surfaces took tampered shapes straight
through: secret-named params rode into the IPC request, an evil
dict/str subclass hook crashed unwrap/envelope and echoed its
secret, container error name/message/reason reprs rode into the
raised error, transport/sidecar exceptions echoed raw text,
garbage envelopes touched the sidecar, a huge/evil kind text
crossed IPC, and verdict backfill accepted extra secret keys,
a container refusal reason (echoed verbatim) and ``"false"``
booleans. Judgement only: the TS core stays the decision-twin
authority; envelope judgement delegates ``failure_value`` and
the verdict backfill only accepts the shape the TS core really
emits. Garbage fails closed, nothing echoes.
"""
from __future__ import annotations

from enum import Enum
from types import MappingProxyType
from typing import Any, Optional

__all__ = [
    "decision_error_parts",
    "decision_kind_fact",
    "decision_verdict_or_none",
    "judged_decision_method",
    "judged_decision_params",
    "judged_decision_space",
]

_KINDS = ("decision_style", "relationship", "boundary")
_ADD_REASONS = frozenset({
    "consent_required", "unknown_kind", "empty_text",
    "text_too_long"})
_REFUSAL_REASONS = frozenset({
    "invalid_fact", "unhashable_kind", "space_mismatch",
    "space_missing", "unknown_method"})
_MAX_ROWS = 1000
_MAX_KIND_TEXT = 64


def judged_decision_space(value: Any) -> Optional[str]:
    """Exact bounded single-token Space; None/blank unbound."""
    if value is None:
        return "global_legacy"
    if type(value) is not str:
        return None
    if not value.strip():
        return "global_legacy"
    from src.common.failure_value import failure_space_or_none
    return failure_space_or_none(value)


def judged_decision_method(value: Any, methods: Any) -> Optional[str]:
    if type(value) is not str:
        return None
    from src.common.failure_value import failure_method_or_none
    return failure_method_or_none(value, methods)


def judged_decision_params(value: Any) -> Optional[dict]:
    """Plain mapping params, secret-named keys dropped; an evil
    dict subclass never runs its hooks."""
    from src.common.failure_value import failure_params_or_none
    if value is not None and type(value) not in (dict, MappingProxyType):
        return None
    return failure_params_or_none(value)


def decision_error_parts(error: Any) -> dict:
    """Judged error parts; a refusal reason only from the TS set."""
    from src.common.failure_value import failure_error_parts
    if type(error) not in (dict, MappingProxyType):
        return {"name": "Error",
                "message": "decision twin core refused",
                "reason": None, "params": {}}
    parts = failure_error_parts(error)
    if parts["message"] == "model failure core refused":
        parts["message"] = "decision twin core refused"
    if parts["name"] != "DecisionTwinCoreError" \
            or parts["reason"] not in _REFUSAL_REASONS:
        # Unknown name/reason text never echoes.
        parts["name"] = "Error"
        parts["reason"] = None
    # Message text never echoes either; reason carries the refusal.
    parts["message"] = "decision twin core refused"
    return parts


def decision_kind_fact(value: Any) -> dict:
    """Kind enum fact: exact bounded text crosses, else typed."""
    if isinstance(value, Enum):
        value = value.value
    if type(value) is str and len(value) <= _MAX_KIND_TEXT:
        return {"kind": "text", "text": value}
    if isinstance(value, (list, dict)):
        return {"kind": "unhashable"}
    return {"kind": "other"}


def _count(value: Any) -> Optional[int]:
    if type(value) is not int or not 0 <= value <= _MAX_ROWS:
        return None
    return value


def decision_verdict_or_none(
        value: Any, method: Any) -> Optional[dict]:
    """TS decision-twin verdict backfill: exact emitted shape."""
    if type(value) is not dict or type(method) is not str:
        return None
    if method == "add":
        if set(value) != {"ok", "reason"} \
                or type(value["ok"]) is not bool:
            return None
        if value["ok"]:
            return dict(value) if value["reason"] is None else None
        return dict(value) if type(value["reason"]) is str \
            and value["reason"] in _ADD_REASONS else None
    if method == "delete":
        if set(value) != {"deleted", "kept_indices", "clear_key"} \
                or type(value["deleted"]) is not bool \
                or type(value["clear_key"]) is not bool:
            return None
        indices = value["kept_indices"]
        if type(indices) is not list or len(indices) > _MAX_ROWS \
                or any(_count(i) is None for i in indices) \
                or len(set(indices)) != len(indices):
            return None
        return dict(value)
    if method == "clear":
        if set(value) != {"count", "clear_key"} \
                or _count(value["count"]) is None \
                or value["clear_key"] is not (value["count"] > 0):
            return None
        return dict(value)
    if method == "summary":
        if set(value) != {"total", "counts", "consent_required"} \
                or _count(value["total"]) is None \
                or value["consent_required"] is not True \
                or type(value["counts"]) is not dict \
                or set(value["counts"]) != set(_KINDS):
            return None
        counts = {k: _count(value["counts"][k]) for k in _KINDS}
        if any(v is None for v in counts.values()) \
                or sum(counts.values()) > value["total"]:
            return None
        return {"total": value["total"], "counts": counts,
                "consent_required": True}
    return None
