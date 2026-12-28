"""Transform shape judgement sole authority (transform-check 2026-12-27).

Stage-check (2026-12-28) residual shapes: rename mapping target
collisions silently overwrote fields, reduce aggregation results
rode inf/secret/container shapes and could overwrite the count /
group fields, join labels could collide, and tampered transform
flags read on. Mapping/agg-result judgement lives here; the
transform bodies delegate and re-judge tampered config at run.


Pipeline transform bodies (``src/pipelines/transforms.py``) took
tampered shapes straight through: bare-string/dict data iterated
as records, predicate/mapper/aggregation exceptions echoed raw
secret text into warnings, unknown operator / keep / join_type
containers echoed in errors, a mapper returning a string rode as
a record, unhashable group/dedup/join keys crashed (dedup
``keep="last"`` uncaught), ``reverse="false"`` reversed,
``keep_original="false"`` kept, ``bool("false")`` read True,
bool cast to int 1, NaN/inf normalized/cast through, container
values ``str()``-repr'd into fields, bare-string field lists
char-split, and garbage aggregations/mappings/ranges crashed
mid-run. Garbage now fails closed: only judged field names,
callables, enums, finite numbers, scalar keys and real records
cross; flags only read real ``True``; warnings carry type names
only. Text judgement delegates to ``failure_value`` (no second
copy). Pipeline base/builder (pipeline-check) and CSV shapes
(csv-check) are not redone here.
"""
from __future__ import annotations

import math
import unicodedata
from typing import Any, Callable, Dict, List, Optional, Tuple

from src.common.failure_value import failure_text_or_empty
from src.common.principal_names import shadow_fold_text

__all__ = [
    "transform_aggregations_or_none",
    "transform_bool_or_none",
    "transform_callable_or_none",
    "transform_enum_or_none",
    "transform_field_names_or_none",
    "transform_field_or_none",
    "transform_flag",
    "transform_key_or_none",
    "transform_mapping_or_none",
    "transform_number_or_none",
    "transform_range_or_none",
    "transform_records_or_none",
    "transform_scalar_text_or_none",
    "transform_agg_result_or_none",
    "TRANSFORM_JOIN_CAP",
]

_MAX_FIELD_CHARS = 128
_MAX_FIELDS = 256
_MAX_RECORDS = 10 ** 6


def _shadow_spelling(value: str) -> bool:
    """Mixed-script homoglyph spelling; pure non-Latin keeps."""
    if not any(ch.isascii() and ch.isalpha() for ch in value):
        return False
    demarked = "".join(
        ch for ch in unicodedata.normalize("NFKD", value)
        if not unicodedata.category(ch).startswith("M")
        and ch not in ("\u200c", "\u200d")).casefold()
    return shadow_fold_text(value) != demarked


def transform_field_or_none(value: Any) -> Optional[str]:
    """Bounded single-line field name only; garbage reads None.

    Fullwidth/NFD spellings canonicalize to the one identity;
    mixed-script homoglyph and pure-punctuation names reject
    (transform-check-b); cafe/star names keep.
    """
    text = failure_text_or_empty(value, _MAX_FIELD_CHARS)
    if not text or _shadow_spelling(text):
        return None
    if not any(ch.isalnum() or ch == "\u2605" for ch in text):
        return None
    return text


def transform_field_names_or_none(value: Any) -> Optional[List[str]]:
    """Real list/tuple of judged field names, deduped; else None.

    A bare string is garbage, never char-split.
    """
    if type(value) not in (list, tuple) or len(value) > _MAX_FIELDS:
        return None
    names: List[str] = []
    for item in value:
        name = transform_field_or_none(item)
        if name is None:
            return None
        if name not in names:
            names.append(name)
    return names


def transform_records_or_none(value: Any) -> Optional[List[Dict[str, Any]]]:
    """Real list/tuple of records; non-dict rows dropped by caller count.

    ``None`` reads as no records (existing contract); a bare
    string/dict is garbage, never iterated as records. Returns
    ``(records, dropped)`` via a two-list shape is avoided: this
    returns only dict rows, caller compares lengths.
    """
    if value is None:
        return []
    if type(value) not in (list, tuple) or len(value) > _MAX_RECORDS:
        return None
    return [row for row in value if type(row) is dict]


def transform_flag(value: Any) -> bool:
    """Only real ``True`` is on; ``"false"``/1/garbage read False."""
    return value is True


def transform_callable_or_none(value: Any) -> Optional[Callable[..., Any]]:
    return value if callable(value) else None


def transform_enum_or_none(value: Any, allowed: Any) -> Optional[str]:
    if type(value) is not str or len(value) > _MAX_FIELD_CHARS:
        return None
    text = unicodedata.normalize("NFKC", value).strip()
    if _shadow_spelling(text):
        return None
    try:
        return text if text in allowed else None
    except TypeError:
        return None


def transform_number_or_none(value: Any) -> Optional[float]:
    """Finite real number (or bounded numeric text); bool/NaN/inf None."""
    if type(value) in (int, float):
        try:
            number = float(value)
        except OverflowError:
            return None
    elif type(value) is str and len(value) <= 64:
        try:
            number = float(unicodedata.normalize("NFKC", value).strip())
        except ValueError:
            return None
    else:
        return None
    if not math.isfinite(number):
        return None
    return number + 0.0 if number == 0 else number


def transform_bool_or_none(value: Any) -> Optional[bool]:
    """Real bool, 0/1, or true/false text only; else None."""
    if type(value) is bool:
        return value
    if type(value) is int and value in (0, 1):
        return bool(value)
    if type(value) is str and len(value) <= 64:
        text = unicodedata.normalize("NFKC", value).strip().lower()
        if text in ("true", "1", "yes"):
            return True
        if text in ("false", "0", "no", ""):
            return False
    return None


def transform_scalar_text_or_none(value: Any) -> Optional[str]:
    """Text form of a scalar only; containers never repr'd."""
    if type(value) is str:
        return value if len(value) <= 8192 else None
    if type(value) is bool:
        return str(value)
    if type(value) is int:
        return str(value) if abs(value) < 10 ** 18 else None
    if type(value) is float and math.isfinite(value):
        return str(value + 0.0 if value == 0 else value)
    return None


def transform_key_or_none(value: Any) -> Optional[Tuple[Any, ...]]:
    """Hashable scalar key wrapped in a tuple; unhashable reads None.

    Wrapping keeps a legitimate ``None`` group key distinct from
    the garbage signal.
    """
    if value is None or type(value) in (str, bool, int):
        if type(value) is str and _shadow_spelling(value):
            return None
        return (value,)
    if type(value) is float and math.isfinite(value):
        return (value + 0.0 if value == 0 else value,)
    if type(value) is tuple:
        parts = []
        for item in value:
            judged = transform_key_or_none(item)
            if judged is None:
                return None
            parts.append(judged[0])
        return (tuple(parts),)
    return None


def transform_mapping_or_none(value: Any) -> Optional[Dict[str, str]]:
    """Dict of judged field -> judged field only; else None."""
    if type(value) is not dict or len(value) > _MAX_FIELDS:
        return None
    mapping: Dict[str, str] = {}
    for key, target in value.items():
        judged_key = transform_field_or_none(key)
        judged_target = transform_field_or_none(target)
        if judged_key is None or judged_target is None \
                or judged_key in mapping \
                or judged_target in mapping.values():
            # Two sources renaming onto one target silently
            # overwrote a field (stage-check).
            return None
        mapping[judged_key] = judged_target
    return mapping


def transform_aggregations_or_none(
    value: Any,
) -> Optional[Dict[str, Tuple[str, Callable[..., Any]]]]:
    """Dict out-field -> (src-field, callable) only; else None."""
    if value is None:
        return {}
    if type(value) is not dict or len(value) > _MAX_FIELDS:
        return None
    aggregations: Dict[str, Tuple[str, Callable[..., Any]]] = {}
    for out_field, spec in value.items():
        judged_out = transform_field_or_none(out_field)
        if judged_out is None or type(spec) not in (list, tuple) \
                or len(spec) != 2:
            return None
        src_field = transform_field_or_none(spec[0])
        agg_func = transform_callable_or_none(spec[1])
        if src_field is None or agg_func is None \
                or judged_out in aggregations:
            return None
        aggregations[judged_out] = (src_field, agg_func)
    return aggregations


def transform_range_or_none(value: Any) -> Optional[Tuple[float, float]]:
    """(min, max) finite numbers with min <= max only; else None."""
    if type(value) not in (list, tuple) or len(value) != 2:
        return None
    low = transform_number_or_none(value[0])
    high = transform_number_or_none(value[1])
    if low is None or high is None or low > high:
        return None
    return (low, high)


TRANSFORM_JOIN_CAP = 10 ** 6


def transform_agg_result_or_none(value: Any) -> Any:
    """Judged scalar aggregation result only; garbage reads None.

    Callable agg results rode inf/NaN, secret text and containers
    straight into output records (stage-check). Finite numbers,
    bools, None and judged text cross; -0.0 normalises.
    """
    if value is None or type(value) is bool:
        return value
    if type(value) in (int, float):
        number = transform_number_or_none(value)
        if number is None:
            return None
        return int(number) if type(value) is int else number
    if type(value) is str:
        judged = failure_text_or_empty(value, 8192)
        if not judged and value:
            return None
        return judged
    return None
