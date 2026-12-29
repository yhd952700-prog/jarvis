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

aggregate-check-d residual shapes: edge/encoded field and group
identities posed beside the bare name, shadow group spellings
double-counted while True/1/1.0 merged into one group, secret
group keys and callable results rode output records, evil
container/int subclasses ran hooks through isinstance gates,
finite inputs summed/averaged to inf, and the moving-average
stage copied whole records (credential fields included)
downstream.  Identity shape delegates to the principal
authority, secret shape to discovery, sensitive keys to audit.
"""
from __future__ import annotations

import math
import unicodedata
from typing import Any, Callable, Dict, List, Optional, Tuple, Union

from src.common.transform_value import (
    transform_callable_or_none,
    transform_enum_or_none,
    transform_field_or_none,
    transform_number_or_none,
    transform_records_or_none,
)

__all__ = [
    "aggregation_aggregations_or_none",
    "aggregation_avg_or_none",
    "aggregation_enum_or_none",
    "aggregation_field_or_none",
    "aggregation_key_or_none",
    "aggregation_number_or_none",
    "aggregation_optional_field_or_none",
    "aggregation_percentiles_or_none",
    "aggregation_positive_int_or_none",
    "aggregation_record_copy",
    "aggregation_records_or_none",
    "aggregation_result_or_none",
    "aggregation_names_collide",
    "aggregation_sum_or_none",
]

_MAX_PERCENTILES = 64
_MAX_WINDOW = 10 ** 6
_MAX_AGGREGATIONS = 256
_MAX_KEY_CHARS = 4096
_MAX_TEXT_CHARS = 8192

BUILTIN_AGGREGATION_NAMES = ("sum", "avg", "count", "min", "max", "median")


def _identity_shape_bad(text: str) -> bool:
    from src.common.principal_names import (
        identity_edge_refused, identity_shape_refused)
    return identity_shape_refused(text) \
        or identity_edge_refused(text)


def aggregation_field_or_none(value: Any) -> Optional[str]:
    """Judged field identity; edge/encoded/traversal spellings
    (``.alice`` / ``../alice`` / ``&#97;lice``) are a second
    field beside the bare name (aggregate-check-d)."""
    judged = transform_field_or_none(value)
    if judged is None or _identity_shape_bad(judged):
        return None
    return judged


def aggregation_optional_field_or_none(
        value: Any) -> Optional[Optional[str]]:
    """None stays None; a judged field passes; garbage reads the
    outer None sentinel via ``(False, None)``-style is avoided by
    returning ``""`` for garbage (never a valid field)."""
    if value is None:
        return None
    return aggregation_field_or_none(value) or ""


def aggregation_records_or_none(
        value: Any) -> Optional[List[Dict[str, Any]]]:
    return transform_records_or_none(value)


def aggregation_number_or_none(value: Any) -> Optional[float]:
    return transform_number_or_none(value)


def aggregation_key_or_none(
        value: Any) -> Optional[Tuple[Any, Tuple[Any, ...]]]:
    """(display, typed identity) group key, or None.

    aggregate-check-d: fullwidth ``alice`` double-counted
    beside ``alice`` while True/1/1.0 merged into one group,
    and secret/edge/encoded keys rode output records.  Text
    keys canonicalise to one identity, typed scalars stay
    distinct groups, secret/shape keys refuse.  Scalar only:
    a tuple key would ride its contents into output records.
    """
    if value is None:
        return None, ("none", None)
    if type(value) is bool:
        return value, ("bool", value)
    if type(value) is int:
        if value.bit_length() > 1024:
            return None
        return value, ("int", value)
    if type(value) is float:
        if not math.isfinite(value):
            return None
        judged = value + 0.0
        return judged, ("float", judged)
    if type(value) is not str or len(value) > _MAX_KEY_CHARS:
        return None
    text = unicodedata.normalize("NFKC", value).strip()
    if not text or _identity_shape_bad(text):
        return None
    from src.common.audit_value import _unsafe
    if any(_unsafe(ch) or unicodedata.category(ch) in ("Zl", "Zp")
           for ch in text):
        return None
    from src.common.discovery_value import _secret_shaped
    if _secret_shaped(text):
        return None
    return text, ("str", text)


def aggregation_enum_or_none(value: Any, allowed: Any) -> Optional[str]:
    return transform_enum_or_none(value, allowed)


def aggregation_positive_int_or_none(value: Any) -> Optional[int]:
    """Exact int in [1, 10**6] only; bool/text/float and evil
    int subclasses (hooks through isinstance) read None."""
    if type(value) is not int:
        return None
    return value if 1 <= value <= _MAX_WINDOW else None


def aggregation_percentiles_or_none(
        value: Any) -> Optional[List[float]]:
    """Exact list/tuple of finite percentiles in [0, 100], deduped.

    A bare string is garbage, never char-split; bool is not a
    percentile; an evil container subclass never runs hooks.
    """
    if type(value) not in (list, tuple) \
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
    """Exact dict out-field -> (src-field, builtin or callable).

    Shadow duplicate out-fields refuse instead of the second
    spelling overwriting the first aggregation.
    """
    if type(value) is not dict \
            or not 1 <= len(value) <= _MAX_AGGREGATIONS:
        return None
    aggregations: Dict[str, Tuple[str, Union[str, Callable[..., Any]]]] = {}
    for out_field, spec in value.items():
        judged_out = aggregation_field_or_none(out_field)
        if judged_out is None or judged_out in aggregations \
                or type(spec) not in (list, tuple) \
                or len(spec) != 2:
            return None
        src_field = aggregation_field_or_none(spec[0])
        agg_spec = transform_enum_or_none(
            spec[1], BUILTIN_AGGREGATION_NAMES) \
            or transform_callable_or_none(spec[1])
        if src_field is None or agg_spec is None:
            return None
        aggregations[judged_out] = (src_field, agg_spec)
    return aggregations


def aggregation_sum_or_none(values: List[float]) -> Optional[float]:
    """Finite sum of judged values; overflow reads None,
    never inf riding output/JSON (aggregate-check-d)."""
    try:
        total = math.fsum(values)
    except OverflowError:
        return None
    if not math.isfinite(total):
        return None
    return total + 0.0


def aggregation_avg_or_none(values: List[float]) -> Optional[float]:
    """Finite mean; empty reads the 0.0 contract.  The naive
    sum/len overflowed to inf for two 1e308 values whose
    true mean is finite (aggregate-check-d)."""
    if not values:
        return 0.0
    try:
        total = math.fsum(values)
    except OverflowError:
        total = math.inf
    if math.isfinite(total):
        return total / len(values) + 0.0
    mean = math.fsum(value / len(values) for value in values)
    return mean + 0.0 if math.isfinite(mean) else None


def aggregation_result_or_none(
        value: Any) -> Tuple[bool, Any]:
    """(ok, judged) callable aggregation result.

    A callable returning a secret/container/NaN/inf rode
    output records unchecked (aggregate-check-d); only
    bounded scalars and non-secret text cross, a legitimate
    None result stays distinguishable from garbage.
    """
    if value is None or type(value) is bool:
        return True, value
    if type(value) is int:
        return (value.bit_length() <= 1024), value
    if type(value) is float:
        return math.isfinite(value), value + 0.0
    if type(value) is str and len(value) <= _MAX_TEXT_CHARS:
        from src.common.audit_value import _unsafe
        from src.common.discovery_value import _secret_shaped
        # aggregate-check-e: bidi/invisible text rode output
        # records while group keys refused it.
        if _secret_shaped(value) or any(
                _unsafe(ch, body=True)
                or unicodedata.category(ch) in ("Zl", "Zp")
                for ch in value):
            return False, None
        return True, value
    return False, None


def aggregation_record_copy(record: Dict[str, Any]) -> Dict[str, Any]:
    """Cleaned record copy for record-preserving stages.

    The moving-average stage copied whole records downstream,
    credential fields and secret values included
    (aggregate-check-d).  Ordinary judged scalar fields keep;
    sensitive-named text fields, secret-shaped values and
    containers drop.  A numeric ``token_count`` is ordinary
    data, not a credential carrier.
    """
    from src.common.audit_value import _sensitive_key, _unsafe
    from src.common.discovery_value import _secret_shaped
    from src.common.output_value import _KEEP
    from src.common.principal_names import shadow_fold_text
    out: Dict[str, Any] = {}
    for key, value in record.items():
        judged_key = aggregation_field_or_none(key)
        if judged_key is None or judged_key in out:
            continue
        # aggregate-check-e: a numeric credential field
        # (api_key=12345) rode the copy; only count-like
        # names keep numeric values.
        if _sensitive_key(judged_key) and shadow_fold_text(
                judged_key) not in _KEEP \
                and type(value) is not str:
            continue
        if type(value) is str:
            if len(value) > _MAX_TEXT_CHARS \
                    or _sensitive_key(judged_key) \
                    or _secret_shaped(value) \
                    or any(_unsafe(ch, body=True)
                           or unicodedata.category(ch)
                           in ("Zl", "Zp") for ch in value):
                continue
            out[judged_key] = value
        elif value is None or type(value) is bool:
            out[judged_key] = value
        elif type(value) is int and value.bit_length() <= 1024:
            out[judged_key] = value
        elif type(value) is float and math.isfinite(value):
            out[judged_key] = value + 0.0
    return out


def aggregation_names_collide(*names: Any) -> bool:
    """True when judged output names shadow-collide.

    aggregate-check-e: an output field named ``count`` or
    the group field silently overwrote the group identity /
    row count in result records (sum/count/group-by/
    percentile/min-max/moving-average faces).  Shadow
    spellings (``Count``, fullwidth) are the same name.
    """
    from src.common.principal_names import shadow_fold_text
    seen = set()
    for name in names:
        if name is None:
            continue
        if type(name) is not str:
            return True
        folded = shadow_fold_text(name)
        if folded in seen:
            return True
        seen.add(folded)
    return False
