"""Aggregation shape judgement sole authority (aggregation-check
2026-12-27).

Pipeline aggregation bodies (``src/pipelines/aggregation.py``) took
tampered shapes straight through: bare-string/dict data and
non-dict rows crashed on ``.get``, a bare string counted its
characters, ``bool`` counted as a number, NaN/inf poisoned
sum/min/max/moving averages, container field names crashed,
container group keys rode into output records, garbage group-by
aggregation specs crashed unpacking, unknown aggregation/window
names echoed raw (secret) text, aggregation exceptions echoed raw
text into warnings, callable group keys crashed the run, and
bool/zero window sizes rode or divided by zero. Garbage now fails
closed: only judged fields, enums, positive window sizes,
percentiles in range, finite numbers, scalar group keys and real
records cross; errors and warnings carry no raw input. Field /
record / number / key judgement delegates to ``transform_value``
(no second copy). Transforms (transform-check), pipeline
base/builder and the dual-engine aggregate contracts are not
redone here.
"""
from __future__ import annotations

from typing import Any, Callable, Dict, List, Optional, Tuple, Union

from src.common.transform_value import (
    transform_callable_or_none,
    transform_enum_or_none,
    transform_field_or_none,
    transform_key_or_none,
    transform_number_or_none,
    transform_records_or_none,
)

__all__ = [
    "aggregation_aggregations_or_none",
    "aggregation_enum_or_none",
    "aggregation_field_or_none",
    "aggregation_key_or_none",
    "aggregation_number_or_none",
    "aggregation_optional_field_or_none",
    "aggregation_percentiles_or_none",
    "aggregation_positive_int_or_none",
    "aggregation_records_or_none",
]

_MAX_PERCENTILES = 64
_MAX_WINDOW = 10 ** 6
_MAX_AGGREGATIONS = 256

BUILTIN_AGGREGATION_NAMES = ("sum", "avg", "count", "min", "max", "median")


def aggregation_field_or_none(value: Any) -> Optional[str]:
    return transform_field_or_none(value)


def aggregation_optional_field_or_none(
        value: Any) -> Optional[Optional[str]]:
    """None stays None; a judged field passes; garbage reads the
    outer None sentinel via ``(False, None)``-style is avoided by
    returning ``""`` for garbage (never a valid field)."""
    if value is None:
        return None
    return transform_field_or_none(value) or ""


def aggregation_records_or_none(
        value: Any) -> Optional[List[Dict[str, Any]]]:
    return transform_records_or_none(value)


def aggregation_number_or_none(value: Any) -> Optional[float]:
    return transform_number_or_none(value)


def aggregation_key_or_none(value: Any) -> Optional[Tuple[Any, ...]]:
    # Scalar only: a tuple key would ride its contents (secrets
    # included) into output records.
    if isinstance(value, tuple):
        return None
    return transform_key_or_none(value)


def aggregation_enum_or_none(value: Any, allowed: Any) -> Optional[str]:
    return transform_enum_or_none(value, allowed)


def aggregation_positive_int_or_none(value: Any) -> Optional[int]:
    """Real int in [1, 10**6] only; bool/text/float garbage None."""
    if isinstance(value, bool) or not isinstance(value, int):
        return None
    return value if 1 <= value <= _MAX_WINDOW else None


def aggregation_percentiles_or_none(
        value: Any) -> Optional[List[float]]:
    """Real list/tuple of finite percentiles in [0, 100], deduped.

    A bare string is garbage, never char-split; bool is not a
    percentile.
    """
    if not isinstance(value, (list, tuple)) \
            or not 1 <= len(value) <= _MAX_PERCENTILES:
        return None
    percentiles: List[float] = []
    for item in value:
        number = transform_number_or_none(item)
        if number is None or not 0.0 <= number <= 100.0:
            return None
        judged = int(number) if float(number).is_integer() else number
        if judged not in percentiles:
            percentiles.append(judged)
    return percentiles


def aggregation_aggregations_or_none(
    value: Any,
) -> Optional[Dict[str, Tuple[str, Union[str, Callable[..., Any]]]]]:
    """Dict out-field -> (src-field, builtin name or callable)."""
    if not isinstance(value, dict) \
            or not 1 <= len(value) <= _MAX_AGGREGATIONS:
        return None
    aggregations: Dict[str, Tuple[str, Union[str, Callable[..., Any]]]] = {}
    for out_field, spec in value.items():
        judged_out = transform_field_or_none(out_field)
        if judged_out is None or not isinstance(spec, (list, tuple)) \
                or len(spec) != 2:
            return None
        src_field = transform_field_or_none(spec[0])
        agg_spec = transform_enum_or_none(
            spec[1], BUILTIN_AGGREGATION_NAMES) \
            or transform_callable_or_none(spec[1])
        if src_field is None or agg_spec is None:
            return None
        aggregations[judged_out] = (src_field, agg_spec)
    return aggregations
