"""Schema shape judgement sole authority (schema-check 20261226).

Pipeline schema/validator definitions and schema-guided argument
repair read caller/model shapes.  A wrong shape reading is fail-open
in the worst places: an unknown schema type passed anything, ``True``
passed ``int``, NaN passed every min/max, a bare-string enum
substring-matched, a bad pattern only warned, and ``"false"`` flags
bool()-read as on.  This module only judges shapes, fail-closed,
delegating label/flag judgement to ``catalog_value``/``policy_value``:
containers are never str()-ified, a bare string is one entry, and
garbage definitions are refused at construction, never at record
time.  Validation policy (what counts as an error) stays with the
validators.
"""
from __future__ import annotations

import math
import re
from typing import Any, Dict, List, Optional, Tuple

from .catalog_value import label_or_none
from .policy_value import strict_bool, strict_int

MAX_FIELDS = 256
MAX_FIELD = 200
MAX_PATTERN = 2000
MAX_ENUM = 256

TYPE_MAP: Dict[str, Any] = {
    "str": str, "string": str, "int": int, "integer": int,
    "float": float, "number": (int, float), "bool": bool,
    "boolean": bool, "list": list, "dict": dict, "object": dict,
}
_RULE_KEYS = {"type", "required", "pattern", "min_length",
              "max_length", "min", "max", "enum"}


def flag_or_none(value: Any, default: bool) -> Optional[bool]:
    """True/False pass, None takes default, ``"false"`` is garbage."""
    return strict_bool(value, default)


def field_entries_or_none(value: Any) -> Optional[List[str]]:
    """Field names: a bare string is one field, never its characters."""
    if isinstance(value, str):
        value = [value]
    if not isinstance(value, (list, tuple)) or not value \
            or len(value) > MAX_FIELDS:
        return None
    out: List[str] = []
    for item in value:
        label = label_or_none(item, MAX_FIELD)
        if label is None:
            return None
        if label not in out:
            out.append(label)
    return out


def finite_or_none(value: Any) -> Optional[float]:
    """Finite real number (never bool/str/NaN/Inf/huge int), else None."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    try:
        out = float(value)
    except OverflowError:
        return None
    return out if math.isfinite(out) else None


def range_pair_or_none(value: Any) -> Optional[Tuple[Optional[float],
                                                     Optional[float]]]:
    """(min, max) pair of finite-or-None bounds with min <= max."""
    if not isinstance(value, (list, tuple)) or len(value) != 2:
        return None
    lo = None if value[0] is None else finite_or_none(value[0])
    hi = None if value[1] is None else finite_or_none(value[1])
    if (value[0] is not None and lo is None) \
            or (value[1] is not None and hi is None):
        return None
    if lo is not None and hi is not None and lo > hi:
        return None
    return (lo, hi)


def pattern_or_none(value: Any):
    """Compiled pattern from a bounded string / compiled pattern."""
    if isinstance(value, re.Pattern):
        return value if value.pattern and len(value.pattern) <= MAX_PATTERN \
            else None
    if not isinstance(value, str) or not value \
            or len(value) > MAX_PATTERN:
        return None
    try:
        return re.compile(value)
    except re.error:
        return None


def type_spec_or_none(value: Any):
    """A type or tuple of types (bool is not int), else None."""
    if isinstance(value, type):
        return value
    if isinstance(value, tuple) and value \
            and all(isinstance(t, type) for t in value):
        return value
    return None


def value_matches_type(value: Any, expected: Any) -> bool:
    """isinstance with bool never counting as int/float/number."""
    if isinstance(value, bool) and expected is not bool \
            and not (isinstance(expected, tuple) and bool in expected):
        return False
    return isinstance(value, expected)


def enum_contains(enum_values: List[Any], value: Any) -> bool:
    """Strict-type membership: True is not 1, "min" is not in "admin"."""
    for item in enum_values:
        if type(item) is type(value) and item == value:
            return True
        if isinstance(item, (int, float)) and not isinstance(item, bool) \
                and isinstance(value, (int, float)) \
                and not isinstance(value, bool) and item == value:
            return True
    return False


def unique_key(value: Any, _depth: int = 0):
    """Hashable strict-type key for any JSON-like value (1 != True)."""
    if value is None or isinstance(value, bool):
        return (type(value).__name__, value)
    if isinstance(value, int):
        return ("int", value)
    if isinstance(value, float):
        return ("float", value if math.isfinite(value) else str(value))
    if isinstance(value, str):
        return ("str", value)
    if _depth > 8:
        return ("deep", type(value).__name__)
    if isinstance(value, (list, tuple)):
        return ("seq", tuple(unique_key(v, _depth + 1) for v in value))
    if isinstance(value, dict):
        return ("map", tuple(sorted(
            ((unique_key(k, _depth + 1), unique_key(v, _depth + 1))
             for k, v in value.items()), key=repr)))
    if isinstance(value, (set, frozenset)):
        return ("set", tuple(sorted(
            (unique_key(v, _depth + 1) for v in value), key=repr)))
    return (type(value).__name__, repr(value)[:200])


def _rule_or_none(rules: Any) -> Optional[Dict[str, Any]]:
    if not isinstance(rules, dict) or set(rules) - _RULE_KEYS:
        return None
    out: Dict[str, Any] = {}
    if "type" in rules:
        name = rules["type"]
        if not isinstance(name, str) \
                or name.strip().lower() not in TYPE_MAP:
            return None
        out["type"] = name.strip().lower()
    if "required" in rules:
        required = flag_or_none(rules["required"], False)
        if required is None:
            return None
        out["required"] = required
    for key in ("min_length", "max_length"):
        if key in rules:
            bound = strict_int(rules[key])
            if bound is None or bound < 0:
                return None
            out[key] = bound
    if out.get("min_length", 0) > out.get("max_length", 1 << 62):
        return None
    for key in ("min", "max"):
        if key in rules:
            bound = finite_or_none(rules[key])
            if bound is None:
                return None
            out[key] = bound
    if "min" in out and "max" in out and out["min"] > out["max"]:
        return None
    if "pattern" in rules:
        pattern = pattern_or_none(rules["pattern"])
        if pattern is None:
            return None
        out["pattern"] = pattern
    if "enum" in rules:
        enum = rules["enum"]
        if not isinstance(enum, (list, tuple)) or not enum \
                or len(enum) > MAX_ENUM:
            return None
        copied = []
        for item in enum:
            if isinstance(item, float) and not math.isfinite(item):
                return None
            if not isinstance(item, (str, int, float, bool, type(None))):
                return None
            copied.append(item)
        out["enum"] = copied
    return out


def schema_fields_or_none(schema: Any) -> Optional[Dict[str, Dict[str, Any]]]:
    """Judged deep copy of ``{"fields": {...}}`` or None.

    Unknown rule keys/types, garbage bounds/patterns/enums and
    ``"false"`` required flags are refused here, so a bad schema can
    never silently validate everything at record time.
    """
    if not isinstance(schema, dict) or set(schema) - {"fields"}:
        return None
    fields = schema.get("fields", {})
    if not isinstance(fields, dict) or len(fields) > MAX_FIELDS:
        return None
    out: Dict[str, Dict[str, Any]] = {}
    for field, rules in fields.items():
        label = label_or_none(field, MAX_FIELD)
        judged = _rule_or_none(rules)
        if label is None or judged is None:
            return None
        out[label] = judged
    return out


MAX_JSON_SCHEMA_NODES = 4096
MAX_JSON_SCHEMA_DEPTH = 64


def json_schema_or_none(schema: Any) -> Optional[Dict[str, Any]]:
    """Judged deep copy of a JSON Schema dict, or None.

    A bool/str/list schema, cyclic or over-deep schema, non-string
    keys, and non-finite floats anywhere (a NaN ``maximum`` bound
    passes everything) are garbage definitions, refused here so the
    validator library never crashes or fail-opens on them.  Keyword
    semantics stay with the mature jsonschema library.
    """
    if not isinstance(schema, dict):
        return None
    seen: set = set()
    nodes = [0]

    def walk(node: Any, depth: int) -> Any:
        nodes[0] += 1
        if nodes[0] > MAX_JSON_SCHEMA_NODES \
                or depth > MAX_JSON_SCHEMA_DEPTH:
            raise ValueError
        # Unbound base-class access (argument-check): an evil
        # dict/list/str subclass nested in a schema never gets its
        # items/iteration hooks run or its secret thrown.
        if isinstance(node, dict):
            if id(node) in seen:
                raise ValueError
            seen.add(id(node))
            out = {}
            for key, value in dict.items(node):
                if type(key) is not str:
                    raise ValueError
                out[key] = walk(value, depth + 1)
            seen.discard(id(node))
            return out
        if isinstance(node, (list, tuple)):
            if id(node) in seen:
                raise ValueError
            seen.add(id(node))
            base = list if isinstance(node, list) else tuple
            out_list = [walk(base.__getitem__(node, i), depth + 1)
                        for i in range(base.__len__(node))]
            seen.discard(id(node))
            return out_list
        if type(node) is float and not math.isfinite(node):
            raise ValueError
        if node is None or type(node) in (str, int, float, bool):
            return node
        raise ValueError

    try:
        judged = walk(schema, 0)
    except (ValueError, RecursionError):
        return None
    return judged if isinstance(judged, dict) else None


def openapi_paths_or_none(spec: Any) -> Optional[Dict[str, Dict[str, str]]]:
    """Judged ``{path: {method: operationId}}`` from an OpenAPI spec.

    Non-mapping spec/paths/path-items, non-string path keys, garbage
    operations and container operationIds are refused (None) instead
    of crashing or str()-ifying into a generated client.  Version
    judgement (``openapi: 3.x``) stays with the caller/library.
    """
    if not isinstance(spec, dict):
        return None
    paths = spec.get("paths")
    if not isinstance(paths, dict) or len(paths) > 4096:
        return None
    methods = ("get", "post", "put", "delete", "patch", "head", "options")
    out: Dict[str, Dict[str, str]] = {}
    for path, item in paths.items():
        if not isinstance(path, str) or not path or len(path) > 2048 \
                or "\n" in path or "\r" in path:
            return None
        if item is None:
            item = {}
        if not isinstance(item, dict):
            return None
        ops: Dict[str, str] = {}
        for method in methods:
            if method not in item:
                continue
            op = item[method]
            if not isinstance(op, dict):
                return None
            operation_id = op.get("operationId", "")
            if operation_id is None:
                operation_id = ""
            if not isinstance(operation_id, str) \
                    or len(operation_id) > 512:
                return None
            ops[method] = operation_id
        out[path] = ops
    return out
