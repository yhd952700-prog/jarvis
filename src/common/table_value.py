"""Table shape sole authority (table-check 20261227).

Residual text-table surfaces took tampered shapes straight
through: a container space stringified (secret included) into
the IPC envelope, unhashable/unknown method crashed or echoed,
bare/secret params rode, non-mapping response/error crashed
unwrap while container error reprs rode, transport/sidecar
exceptions echoed raw text, garbage envelopes touched the
sidecar, and the verdict backfill crashed on a non-mapping
result, wrapped a negative ragged/selected index onto another
row, and KeyErrored on an unknown action. Judgement only: the
TS core stays the table authority; envelope judgement delegates
``failure_value`` and the verdict backfill only accepts the
shape the TS core really emits. Garbage fails closed, nothing
echoes.
"""
from __future__ import annotations

from types import MappingProxyType
from typing import Any, Optional

__all__ = [
    "judged_table_method",
    "judged_table_params",
    "judged_table_space",
    "record_verdict_or_none",
    "rule_verdict_or_none",
    "table_error_parts",
    "table_verdict_or_none",
    "widths_verdict_or_none",
]

_MAX_WIDTH = 10_000_000
_REFUSALS = frozenset({
    "refuse_empty", "refuse_rule", "refuse_max",
    "refuse_separator"})


def judged_table_space(value: Any) -> Optional[str]:
    from src.common.failure_value import failure_space_or_none
    return failure_space_or_none(value)


def judged_table_method(value: Any, methods: Any) -> Optional[str]:
    from src.common.failure_value import failure_method_or_none
    return failure_method_or_none(value, methods)


def judged_table_params(value: Any) -> Optional[dict]:
    """Plain mapping params, secret-named keys dropped; an evil
    dict subclass never runs its hooks."""
    from src.common.failure_value import failure_params_or_none
    if value is not None and type(value) not in (dict, MappingProxyType):
        return None
    return failure_params_or_none(value)


def table_error_parts(error: Any) -> dict:
    from src.common.failure_value import failure_error_parts
    parts = failure_error_parts(error)
    if parts["message"] == "model failure core refused":
        parts["message"] = "text table core refused"
    return parts


def _index(value: Any, bound: int) -> bool:
    return type(value) is int and 0 <= value < bound


def _actions(value: Any, classes: Any) -> bool:
    return type(value) is str and len(value) == len(classes) \
        and set(value) <= {"K", "S", "R"}


def table_verdict_or_none(value: Any, head_classes: Any,
                          body_classes: Any) -> Optional[dict]:
    """TS table-phase verdict: only the emitted shape."""
    if type(value) is not dict:
        return None
    action = value.get("action")
    if action in _REFUSALS and set(value) == {"action"}:
        return value
    if action == "refuse_ragged" \
            and set(value) == {"action", "row_index"} \
            and _index(value["row_index"], len(body_classes)):
        return value
    if action != "table_ok" or set(value) != {
            "action", "head_actions", "body_actions"}:
        return None
    head = value["head_actions"]
    body = value["body_actions"]
    if type(head) is not list or len(head) != len(head_classes) \
            or type(body) is not list \
            or len(body) != len(body_classes):
        return None
    if not all(_actions(a, c) for a, c in zip(head, head_classes)):
        return None
    for row_actions, row_classes in zip(body, body_classes):
        if type(row_actions) is not list \
                or len(row_actions) != len(row_classes) \
                or not all(_actions(a, c) for a, c in
                           zip(row_actions, row_classes)):
            return None
    return value


def widths_verdict_or_none(value: Any,
                           columns: Any) -> Optional[dict]:
    if type(value) is not dict or set(value) != {"action", "widths"} \
            or value.get("action") != "widths":
        return None
    widths = value["widths"]
    if type(widths) is not list or len(widths) != len(columns) \
            or not all(type(w) is int and 0 <= w <= _MAX_WIDTH
                       for w in widths):
        return None
    return value


def rule_verdict_or_none(value: Any) -> Optional[dict]:
    if type(value) is not dict:
        return None
    if value == {"action": "rule_columns"}:
        return value
    if set(value) == {"action", "rule_width"} \
            and value.get("action") == "rule_full" \
            and type(value["rule_width"]) is int \
            and 0 <= value["rule_width"] <= _MAX_WIDTH:
        return value
    return None


def record_verdict_or_none(value: Any, staged: Any,
                           local_keys: Any) -> Optional[dict]:
    if type(value) is not dict:
        return None
    action = value.get("action")
    if action in ("record_empty", "refuse_no_keys") \
            and set(value) == {"action"}:
        return value
    if action == "refuse_non_mapping" \
            and set(value) == {"action", "record_index"} \
            and _index(value["record_index"], len(staged)):
        return value
    if action != "record_ok" or set(value) != {"action", "selected"}:
        return None
    selected = value["selected"]
    if type(selected) is not list or not selected:
        return None
    for entry in selected:
        if type(entry) is not dict or set(entry) != {
                "record_index", "key_index"}:
            return None
        ri, ki = entry["record_index"], entry["key_index"]
        if not _index(ri, len(local_keys)) \
                or not _index(ki, len(local_keys[ri])):
            return None
    return value
