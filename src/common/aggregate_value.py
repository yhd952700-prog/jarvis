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
    "aggregate_result_rows", "aggregate_text",
    "aggregate_latency", "aggregate_name",
    "aggregate_registry", "aggregate_kpi_row",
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


# --- aggregate-check-b: employee aggregate residual shapes ---
# aggregate_results / aggregate_pool_kpi read live state that may
# be tampered: garbage results/rows must never crash, container
# result/error/name must never ride (secret included), garbage
# latency must never crash or poison the average, a bare-string
# registry must never count characters.

_MAX_ROWS = 10000
_MAX_RESULT_TEXT = 20000


def aggregate_result_rows(value: Any) -> list:
    """Judged result rows only; garbage container reads no
    rows, a garbage row reads an empty row (still counted).

    Shadow status/result/error/latency fields are that field
    (kpi-check): a shadow ``completed`` never hides finished
    work, exact+shadow conflicts read an empty row.
    """
    if type(value) is not dict:
        return []
    from src.common.report_value import _fields, judged_report_vocab
    rows = []
    for row in list(value.values())[:_MAX_ROWS]:
        fields = _fields(row, ("status", "result", "error",
                               "latency_ms"))
        if fields is None:
            rows.append({})
            continue
        rows.append({
            "status": judged_report_vocab(
                fields.get("status"),
                ("pending", "assigned", "running", "completed",
                 "failed")),
            "result": aggregate_text(fields.get("result")),
            "error": aggregate_text(fields.get("error")),
            "latency_ms": aggregate_latency(
                fields.get("latency_ms")),
        })
    return rows


def aggregate_text(value: Any) -> str:
    """Bounded real text only; containers read empty, never
    repr.  Secret-shaped (exact or separator-split) and
    invisible/noncharacter text never rides (kpi-check);
    ordinary prose, café and emoji keep."""
    if type(value) is not str:
        return ""
    text = value[:_MAX_RESULT_TEXT]
    from src.common.report_value import _secret, _unsafe
    if _unsafe(text) or _secret(text):
        return ""
    return text


def aggregate_latency(value: Any) -> float:
    """Finite non-negative latency ms; garbage reads 0."""
    if type(value) not in (int, float):
        return 0.0
    if type(value) is int and value.bit_length() > 1024:
        return 0.0
    number = float(value)
    if not math.isfinite(number) or number < 0:
        return 0.0
    return min(number, 1e12) + 0.0


def aggregate_name(value: Any) -> str:
    from src.common.report_value import report_text
    return report_text(value)


def aggregate_registry(value: Any) -> dict:
    """Real dict registry, bounded text keys (report authority)."""
    from src.common.report_value import report_mapping
    return report_mapping(value)


def aggregate_kpi_row(value: Any) -> Optional[dict]:
    """Whitelist-cleaned KPI row (report authority, kpi-check):
    shadow fields read true values, the success rate is
    derived, unknown/secret fields never ride; garbage and
    exact+shadow conflicts read None."""
    from src.common.report_value import clean_kpi_report_row
    return clean_kpi_report_row(value)
