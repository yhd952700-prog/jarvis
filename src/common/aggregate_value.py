"""Aggregate shape judgement sole authority (aggregate-check 20261227).

Evaluation-aggregate contract shapes may be garbage: a container
space/method/params must never ride (repr, secret fields included)
into the IPC envelope, an unhashable method must never crash the
build, bare-string values/tokens must never char-split into the
judgement, and a container verdict/error must never echo back or
crash the decode. Judgement delegates to failure_value; no second
copy of the rules.
"""
from __future__ import annotations

import math
import re
from collections.abc import Mapping
from typing import Any, Optional

__all__ = [
    "aggregate_decode_num",
    "aggregate_error_parts",
    "aggregate_verdict_count",
    "aggregate_verdict_float",
    "judged_aggregate_groups",
    "judged_aggregate_method",
    "judged_aggregate_params",
    "judged_aggregate_space",
    "judged_aggregate_tokens",
    "judged_aggregate_values",
    "judged_aggregate_verdict",
]


def judged_aggregate_space(value: Any) -> Optional[str]:
    """Bounded single-token envelope Space; garbage reads None."""
    from src.common.failure_value import failure_space_or_none
    return failure_space_or_none(value)


def judged_aggregate_method(value: Any, methods: Any) -> Optional[str]:
    from src.common.failure_value import failure_method_or_none
    return failure_method_or_none(value, methods)


def judged_aggregate_params(value: Any) -> Optional[dict]:
    """Real mapping params, secret-named keys dropped; else None."""
    from src.common.failure_value import failure_params_or_none
    return failure_params_or_none(value)


def aggregate_error_parts(error: Any) -> dict:
    from src.common.failure_value import failure_error_parts
    parts = failure_error_parts(error)
    if parts["message"] == "model failure core refused":
        parts["message"] = "evaluation aggregate core refused"
    return parts


def judged_aggregate_values(value: Any) -> Optional[list]:
    """Real list/tuple of operands only; a bare string/dict is
    garbage, never char/key-split into the judgement."""
    if not isinstance(value, (list, tuple)):
        return None
    return list(value)


def judged_aggregate_tokens(value: Any) -> Optional[list]:
    """Real list/tuple of real text tokens only; garbage reads
    None (token text itself never crosses IPC, only codes)."""
    if not isinstance(value, (list, tuple)):
        return None
    if any(not isinstance(t, str) for t in value):
        return None
    return list(value)


def judged_aggregate_groups(value: Any) -> Optional[list]:
    """Real list/tuple of (real name, judged values) pairs only."""
    if not isinstance(value, (list, tuple)):
        return None
    groups = []
    for item in value:
        if not isinstance(item, (list, tuple)) or len(item) != 2:
            return None
        name, values = item
        judged = judged_aggregate_values(values)
        if not isinstance(name, str) or judged is None:
            return None
        groups.append((name, judged))
    return groups


def judged_aggregate_verdict(value: Any) -> Optional[dict]:
    """Real mapping verdict only; garbage reads None."""
    if not isinstance(value, Mapping):
        return None
    return dict(value)


_ENCODE_FLOAT_TEXT = re.compile(
    r"-?(?:0|[1-9]\d*)(?:\.\d+)?(?:[eE][+-]?\d+)?\Z")


def _encoded_float_or_none(value: Any) -> Optional[float]:
    """TS encodeFloat verdict text (JS String(number)) or a
    real number; nan/inf/underscore/space forms refuse."""
    if isinstance(value, str):
        if len(value) > 64 or not _ENCODE_FLOAT_TEXT.match(value):
            return None
        value = float(value)
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    number = float(value)
    return number if math.isfinite(number) else None


def aggregate_verdict_float(verdict: Any, key: str) -> Optional[float]:
    """Finite verdict float: the TS core encodeFloats it as
    canonical decimal text; bool/container/other-string
    garbage reads None."""
    if not isinstance(verdict, Mapping):
        return None
    return _encoded_float_or_none(verdict.get(key))


def aggregate_verdict_count(verdict: Any, key: str) -> Optional[int]:
    if not isinstance(verdict, Mapping):
        return None
    value = verdict.get(key)
    if isinstance(value, bool) or not isinstance(value, int) \
            or value < 0:
        return None
    return value


def aggregate_decode_num(fact: Any) -> Optional[Any]:
    """Judged numeric fact decode: exact int text or finite real
    double only; garbage reads None."""
    if not isinstance(fact, Mapping):
        return None
    kind = fact.get("t")
    value = fact.get("v")
    if kind == "int":
        if isinstance(value, bool):
            return None
        if isinstance(value, int):
            return value
        if isinstance(value, str) and value.lstrip("-").isdigit() \
                and len(value) <= 64:
            return int(value)
        return None
    if kind == "float":
        return _encoded_float_or_none(value)
    return None
