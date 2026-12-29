"""Transform shape judgement sole authority (transform-check 2026-12-27).

Transform-check-d (2026-12-28) residual shapes: computed
containers rode nested secret/inf/evil/cycle values (only the
outer length was judged), deep tuple keys crashed sort/join
with RecursionError, and normalize fields x+x_norm overwrote
the input field with the _norm output. Computed values are
deep-judged under a node budget, keys are depth/node bounded,
and normalize output collisions reject here.

Transform-check-c (2026-12-28) residual shapes: True/1/1.0
merged into one typed key (group/dedup/join), edge/encoded
field spellings posed beside the bare field, shadow-blank
enum/bool spellings read true, and shadow-duplicate type-map /
normalize fields silently overwrote. Keys are typed, field
shape delegates to the principal identity-shape authority,
text strips OWS only, and type-map/normalize judgement lives
here for init and tampered-config re-judgement alike.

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
from src.common.principal_names import (
    identity_shape_refused,
    shadow_fold_text,
)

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
    "transform_computed_ok",
    "transform_normalize_fields_or_none",
    "transform_type_map_or_none",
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
    # Edge/encoded/traversal/ADS/device spellings pose beside
    # the bare field (transform-check-c); shape judgement
    # delegates to the principal authority. Underscore/star
    # edges keep (_id is a real column).
    if identity_shape_refused(text) or ".." in text:
        return None
    for edge in (text[0], text[-1]):
        category = unicodedata.category(edge)
        if category[0] in "PS" and category != "So" and edge != "_":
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


def _shadow_blank(value: str) -> bool:
    """Non-OWS whitespace padding (NFKC would fold it to space)."""
    return any(ch.isspace() and ch not in " \t" for ch in value)


def transform_enum_or_none(value: Any, allowed: Any) -> Optional[str]:
    if type(value) is not str or len(value) > _MAX_FIELD_CHARS \
            or _shadow_blank(value):
        return None
    # OWS only: shadow-blank padding is a second spelling,
    # never stripped into the canonical enum.
    text = unicodedata.normalize("NFKC", value).strip(" \t")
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
    elif type(value) is str and len(value) <= 64 \
            and not _shadow_blank(value):
        text = unicodedata.normalize("NFKC", value).strip(" \t")
        if any(ch.isspace() for ch in text) or "_" in text:
            # float() accepts 1_0; underscore grouping is not a
            # canonical numeric spelling (transform-check-d).
            return None
        try:
            number = float(text)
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
    if type(value) is str and len(value) <= 64 \
            and not _shadow_blank(value):
        text = unicodedata.normalize("NFKC", value).strip(" \t").lower()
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
    """Typed hashable scalar key; unhashable reads None.

    ``(tag, value)`` keeps True / 1 / 1.0 / "1" distinct --
    untagged they hash-merged into one group/dedup/join key
    (transform-check-c). A legitimate ``None`` key stays
    distinct from the garbage signal. -0.0 normalises.
    """
    if value is None:
        return ("none", None)
    if type(value) is bool:
        return ("bool", value)
    if type(value) is int:
        return ("int", value)
    if type(value) is str:
        if _shadow_spelling(value):
            return None
        return ("str", value)
    if type(value) is float and math.isfinite(value):
        return ("float", value + 0.0 if value == 0 else value)
    if type(value) is tuple:
        return _tuple_key_or_none(value, 0, [10000])
    return None


def _tuple_key_or_none(
    value: Tuple[Any, ...], depth: int, budget: List[int],
) -> Optional[Tuple[Any, ...]]:
    # Unbounded tuple nesting crashed sort/join with
    # RecursionError and a huge flat tuple rode whole
    # (transform-check-d); depth/node bounded, never crash.
    if depth > 32 or len(value) > budget[0]:
        return None
    budget[0] -= len(value)
    parts = []
    for item in value:
        if type(item) is tuple:
            judged = _tuple_key_or_none(item, depth + 1, budget)
        else:
            judged = transform_key_or_none(item)
        if judged is None:
            return None
        parts.append(judged)
    return ("tuple", tuple(parts))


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


def transform_computed_ok(value: Any) -> bool:
    """Computed scalar/container shape only; secret/inf/evil no.

    Map value_func and callable type-cast results rode secret
    text and inf straight into records while aggregation
    results were judged (transform-check-c). Exact containers
    cross (a computed list field is legitimate); exact scalars
    must be finite/judged text. Containers are deep-judged:
    nested secret/inf/evil/cycle shapes rode under a judged
    outer length (transform-check-d).
    """
    return _computed_ok(value, 0, [100000], set())


def _computed_ok(
    value: Any, depth: int, budget: List[int], path: set,
) -> bool:
    if budget[0] <= 0 or depth > 32:
        return False
    budget[0] -= 1
    if value is None or type(value) is bool:
        return True
    if type(value) in (int, float):
        return transform_number_or_none(value) is not None
    if type(value) is str:
        return bool(failure_text_or_empty(value, 8192)) or not value
    if type(value) in (list, tuple, dict):
        if id(value) in path or len(value) > budget[0]:
            return False
        path.add(id(value))
        try:
            if type(value) is dict:
                for key, item in value.items():
                    if type(key) is str:
                        if key and not failure_text_or_empty(
                                key, 8192):
                            return False
                    elif type(key) is int:
                        if abs(key) >= 10 ** 18:
                            return False
                    elif key is not None and type(key) is not bool:
                        return False
                    if not _computed_ok(
                            item, depth + 1, budget, path):
                        return False
                return True
            return all(
                _computed_ok(item, depth + 1, budget, path)
                for item in value)
        finally:
            path.discard(id(value))
    return False


def transform_type_map_or_none(value: Any) -> Optional[Dict[str, Any]]:
    """Dict judged-field -> judged cast target only; else None.

    Shadow-duplicate fields silently overwrote, and a tampered
    ``dict`` target cast records into containers
    (transform-check-c). Targets: int/float/str/bool (name or
    type) or a non-type callable.
    """
    if type(value) is not dict or len(value) > _MAX_FIELDS:
        return None
    judged: Dict[str, Any] = {}
    for field_name, target in value.items():
        judged_field = transform_field_or_none(field_name)
        if judged_field is None or judged_field in judged:
            return None
        if type(target) is str:
            lowered = unicodedata.normalize("NFKC", target) \
                .strip(" \t").lower()
            if transform_enum_or_none(
                    lowered, ("int", "float", "str", "bool")) is None:
                return None
            target = lowered
        elif isinstance(target, type):
            if target not in (int, float, str, bool):
                return None
        elif not callable(target):
            return None
        judged[judged_field] = target
    return judged


def transform_normalize_fields_or_none(
    fields: Any, min_max: Any,
) -> Optional[Tuple[Any, Any]]:
    """Judged normalize fields/min_max pair only; else None.

    Shadow-duplicate fields silently overwrote and a tampered
    bare-string fields char-split into single-letter fields
    (transform-check-c). Dict fields beside min_max is
    ambiguous, never silently ignored.
    """
    if type(fields) is dict:
        if min_max is not None:
            return None
        judged_fields: Dict[str, Tuple[float, float]] = {}
        for field_name, bounds in fields.items():
            judged_field = transform_field_or_none(field_name)
            judged_range = transform_range_or_none(bounds)
            if judged_field is None or judged_range is None \
                    or judged_field in judged_fields:
                return None
            judged_fields[judged_field] = judged_range
        if any(f"{name}_norm" in judged_fields
               for name in judged_fields):
            # x + x_norm: the _norm output overwrote the
            # x_norm input field (transform-check-d).
            return None
        return judged_fields, None
    judged_names = transform_field_names_or_none(fields)
    if not judged_names or any(
            f"{name}_norm" in judged_names for name in judged_names):
        return None
    if min_max is None:
        return judged_names, None
    if type(min_max) is not dict or len(min_max) > _MAX_FIELDS:
        return None
    judged_min_max: Dict[str, Tuple[float, float]] = {}
    for field_name, bounds in min_max.items():
        judged_field = transform_field_or_none(field_name)
        judged_range = transform_range_or_none(bounds)
        if judged_field is None or judged_range is None \
                or judged_field in judged_min_max:
            return None
        judged_min_max[judged_field] = judged_range
    if any(name not in judged_names for name in judged_min_max):
        # Ranges for unlisted fields were silently ignored.
        return None
    return judged_names, judged_min_max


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
