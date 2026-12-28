"""Schema shape judgement sole authority (schema-check 20261226).

Pipeline schema/validator definitions and schema-guided argument
repair read caller/model shapes.  A wrong shape reading is fail-open
in the worst places: an unknown schema type passed anything, ``True``
passed ``int``, NaN passed every min/max, a bare-string enum
substring-matched, a bad pattern only warned, and ``"false"`` flags
bool()-read as on.  This module only judges shapes, fail-closed,
delegating label/flag judgement to ``catalog_value``/``policy_value``:
containers are never str()-ified, a bare string is one entry,
exact types only and secret-shaped text never rides, and
garbage definitions are refused at construction, never at record
time.  Validation policy (what counts as an error) stays with the
validators.
"""
from __future__ import annotations

import hashlib
import math
import re
import unicodedata
from typing import Any, Dict, List, Optional, Tuple

from .catalog_value import label_or_none
from .policy_value import strict_bool
from .session_value import secret_shaped_text

MAX_FIELDS = 256
MAX_FIELD = 200
MAX_PATTERN = 2000
MAX_ENUM = 256
MAX_LENGTH_BOUND = 10_000_000
MAX_ENUM_TEXT = 10_000
MAX_JSON_SCHEMA_STRING = 65_536
MAX_JSON_SCHEMA_CHARS = 1_000_000
_UNSAFE_CATEGORIES = {"Cc", "Cf", "Cs", "Zl", "Zp"}


def _unsafe_text(text: str) -> bool:
    """Secret-shaped / bidi / surrogate / control text never rides."""
    return secret_shaped_text(text) or any(
        unicodedata.category(ch) in _UNSAFE_CATEGORIES for ch in text)


def _label_or_none(value: Any) -> Optional[str]:
    if type(value) is not str:
        return None
    label = label_or_none(value, MAX_FIELD)
    return label if label is not None and not _unsafe_text(label) else None


TYPE_MAP: Dict[str, Any] = {
    "str": str, "string": str, "int": int, "integer": int,
    "float": float, "number": (int, float), "bool": bool,
    "boolean": bool, "list": list, "dict": dict, "object": dict,
}
_RULE_KEYS = {"type", "required", "pattern", "min_length",
              "max_length", "min", "max", "enum"}


def flag_or_none(value: Any, default: bool) -> Optional[bool]:
    """True/False pass, None takes default, ``"false"`` is garbage."""
    if type(default) is not bool:
        return None
    return strict_bool(value, default)


def field_entries_or_none(value: Any) -> Optional[List[str]]:
    """Field names: a bare string is one field, never its characters."""
    if type(value) is str:
        value = [value]
    if type(value) not in (list, tuple) or not value \
            or len(value) > MAX_FIELDS:
        return None
    out: List[str] = []
    for item in value:
        label = _label_or_none(item)
        if label is None:
            return None
        if label not in out:
            out.append(label)
    return out


def finite_or_none(value: Any) -> Optional[float]:
    """Finite real number (never bool/str/NaN/Inf/huge int), else None."""
    if type(value) not in (int, float):
        return None
    if type(value) is int and value.bit_length() > 1024:
        return None
    out = float(value)
    return out if math.isfinite(out) else None


def range_pair_or_none(value: Any) -> Optional[Tuple[Optional[float],
                                                     Optional[float]]]:
    """(min, max) pair of finite-or-None bounds with min <= max."""
    if type(value) not in (list, tuple) or len(value) != 2:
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
    if type(value) is re.Pattern:
        pat = value.pattern
        return value if type(pat) is str and pat \
            and len(pat) <= MAX_PATTERN and not _unsafe_text(pat) else None
    if type(value) is not str or not value \
            or len(value) > MAX_PATTERN or _unsafe_text(value):
        return None
    try:
        return re.compile(value)
    except re.error:
        return None


def type_spec_or_none(value: Any):
    """A type or tuple of types (bool is not int), else None.

    Only exact-metaclass types: an evil metaclass ``__instancecheck__``
    must never forge a match, and an evil tuple ``__contains__`` must
    never forge bool membership.
    """
    if type(value) is type:
        return value
    if type(value) is tuple and value and len(value) <= 16 \
            and all(type(t) is type for t in value):
        return value
    return None


def value_matches_type(value: Any, expected: Any) -> bool:
    """isinstance with bool never counting as int/float/number."""
    judged = type_spec_or_none(expected)
    if judged is None:
        return False
    if type(value) is bool and judged is not bool \
            and not (type(judged) is tuple
                     and any(t is bool for t in judged)):
        return False
    return isinstance(value, judged)


def enum_contains(enum_values: List[Any], value: Any) -> bool:
    """Strict-type membership: True is not 1, "min" is not in "admin".

    Exact containers/scalars only, so an evil ``__eq__``/iteration
    hook can never forge membership.
    """
    if type(enum_values) not in (list, tuple) \
            or len(enum_values) > MAX_ENUM:
        return False
    if value is not None and type(value) not in (str, int, float, bool):
        return False
    for item in enum_values:
        if item is not None and type(item) not in (str, int, float, bool):
            continue
        if type(item) is type(value) and item == value:
            return True
        if type(item) in (int, float) and type(value) in (int, float) \
                and item == value:
            return True
    return False


def unique_key(value: Any, _depth: int = 0, _budget: Any = None):
    """Hashable strict-type key for any JSON-like value (1 != True).

    Exact types only: evil subclass iteration/eq/repr hooks never
    run, huge text/ints are digested instead of copied into the key,
    and containers share one node budget (over-budget/deep/other
    values key by identity, never a false duplicate).
    """
    if _budget is None:
        _budget = [10_000]
    _budget[0] -= 1
    if _budget[0] < 0 or _depth > 8:
        return ("object", id(value))
    if value is None or type(value) is bool:
        return (type(value).__name__, value)
    if type(value) is int:
        if value.bit_length() <= 256:
            return ("int", value)
        raw = value.to_bytes((value.bit_length() + 8) // 8, "little",
                             signed=True)
        return ("int-sha256", hashlib.sha256(raw).hexdigest())
    if type(value) is float:
        return ("float", value if math.isfinite(value) else str(value))
    if type(value) is str:
        if len(value) <= 1000:
            return ("str", value)
        digest = hashlib.sha256(
            value.encode("utf-8", "surrogatepass")).hexdigest()
        return ("str-sha256", len(value), digest)
    if type(value) in (list, tuple):
        return ("seq", tuple(
            unique_key(v, _depth + 1, _budget) for v in value))
    if type(value) is dict:
        return ("map", tuple(sorted(
            ((unique_key(k, _depth + 1, _budget),
              unique_key(v, _depth + 1, _budget))
             for k, v in value.items()), key=repr)))
    if type(value) in (set, frozenset):
        return ("set", tuple(sorted(
            (unique_key(v, _depth + 1, _budget) for v in value),
            key=repr)))
    return ("object", id(value))


def _rule_or_none(rules: Any) -> Optional[Dict[str, Any]]:
    if type(rules) is not dict \
            or any(type(k) is not str for k in rules) \
            or set(rules) - _RULE_KEYS:
        return None
    out: Dict[str, Any] = {}
    if "type" in rules:
        name = rules["type"]
        if type(name) is not str or len(name) > 64 \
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
            bound = rules[key]
            if type(bound) is not int or not 0 <= bound <= MAX_LENGTH_BOUND:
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
        if type(enum) not in (list, tuple) or not enum \
                or len(enum) > MAX_ENUM:
            return None
        copied = []
        for item in enum:
            if item is not None and type(item) not in \
                    (str, int, float, bool):
                return None
            if type(item) is float and not math.isfinite(item):
                return None
            if type(item) is int and item.bit_length() > 1024:
                return None
            if type(item) is str and (len(item) > MAX_ENUM_TEXT
                                      or _unsafe_text(item)):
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
    if type(schema) is not dict \
            or any(type(k) is not str for k in schema) \
            or set(schema) - {"fields"}:
        return None
    fields = schema.get("fields", {})
    if type(fields) is not dict or len(fields) > MAX_FIELDS:
        return None
    out: Dict[str, Dict[str, Any]] = {}
    for field, rules in fields.items():
        label = _label_or_none(field)
        judged = _rule_or_none(rules)
        if label is None or judged is None or label in out:
            # Duplicate normalised labels must not silently
            # overwrite an earlier field's rules.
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
    validator library never crashes or fail-opens on them.  Exact
    types only (evil subclass hooks never run); strings are bounded
    in total and secret-shaped/bidi/surrogate text and astronomical
    ints never ride into the validator or its error echoes.  Keyword
    semantics stay with the mature jsonschema library.
    """
    if type(schema) is not dict:
        return None
    seen: set = set()
    nodes = [0]
    chars = [0]

    def judged_text(text: str, cap: int) -> str:
        chars[0] += len(text)
        if len(text) > cap or chars[0] > MAX_JSON_SCHEMA_CHARS \
                or _unsafe_text(text):
            raise ValueError
        return text

    def walk(node: Any, depth: int) -> Any:
        nodes[0] += 1
        if nodes[0] > MAX_JSON_SCHEMA_NODES \
                or depth > MAX_JSON_SCHEMA_DEPTH:
            raise ValueError
        if type(node) is dict:
            if id(node) in seen:
                raise ValueError
            seen.add(id(node))
            out = {}
            for key, value in node.items():
                if type(key) is not str:
                    raise ValueError
                out[judged_text(key, 512)] = walk(value, depth + 1)
            seen.discard(id(node))
            return out
        if type(node) in (list, tuple):
            if id(node) in seen:
                raise ValueError
            seen.add(id(node))
            out_list = [walk(item, depth + 1) for item in node]
            seen.discard(id(node))
            return out_list
        if type(node) is float and not math.isfinite(node):
            raise ValueError
        if type(node) is int and node.bit_length() > 1024:
            raise ValueError
        if type(node) is str:
            return judged_text(node, MAX_JSON_SCHEMA_STRING)
        if node is None or type(node) in (int, float, bool):
            return node
        raise ValueError

    try:
        judged = walk(schema, 0)
    except (ValueError, RecursionError):
        return None
    return judged if type(judged) is dict else None


_OPENAPI_METHODS = ("get", "post", "put", "delete", "patch", "head",
                    "options", "trace")
_OPENAPI_VERSION_RE = re.compile(r"3\.[0-9]{1,3}(\.[0-9]{1,3})?\Z")
_TEMPLATE_VAR_RE = re.compile(r"[A-Za-z0-9_]+\Z")


def openapi_version_or_none(value: Any) -> Optional[str]:
    """Judged OpenAPI 3.x version text, else None.

    A bare ``^3\\.`` prefix accepted ``3.``, ``3.evil``, a 100k-digit
    version and a secret-shaped newline tail as a valid contract.
    Only exact bounded ``3.<minor>[.<patch>]`` rides.
    """
    if type(value) is not str or len(value) > 16 \
            or _unsafe_text(value) \
            or not _OPENAPI_VERSION_RE.match(value):
        return None
    return value


def _openapi_path_ok(path: str) -> bool:
    """One judged OpenAPI path template.

    Paths are emitted verbatim into the generated client, so a
    scheme/authority, query, fragment, whitespace, quote, backslash,
    dot segment, empty segment or unbalanced/duplicate template
    variable is garbage, never a route.
    """
    if not path.startswith("/") or _unsafe_text(path):
        return False
    if any(ch in path for ch in ' \t"\\?#<>'):
        return False
    if "//" in path:
        return False
    for segment in path.split("/"):
        if segment in (".", ".."):
            return False
    seen_vars = set()
    index = 0
    while index < len(path):
        ch = path[index]
        if ch == "%":
            if not re.match(r"[0-9A-Fa-f]{2}", path[index + 1:index + 3]):
                return False
            index += 3
            continue
        if ch == "{":
            end = path.find("}", index + 1)
            if end < 0:
                return False
            var = path[index + 1:end]
            if not _TEMPLATE_VAR_RE.match(var) or var in seen_vars:
                return False
            seen_vars.add(var)
            index = end + 1
            continue
        if ch == "}":
            return False
        index += 1
    return True


def openapi_paths_or_none(spec: Any) -> Optional[Dict[str, Dict[str, str]]]:
    """Judged ``{path: {method: operationId}}`` from an OpenAPI spec.

    Non-mapping spec/paths/path-items, non-string path keys, garbage
    operations and container operationIds are refused (None) instead
    of crashing or str()-ifying into a generated client.  Exact
    types only, and secret-shaped/bidi/surrogate paths or ids never
    ride into the generated client.  Garbage path templates, unknown
    or uppercase method keys, unresolved ``$ref`` path items and
    duplicate operationIds are refused rather than silently dropped
    (a dropped operation reads as a smaller, valid contract).
    Version judgement is ``openapi_version_or_none``.
    """
    if type(spec) is not dict:
        return None
    paths = spec.get("paths")
    if type(paths) is not dict or len(paths) > 4096:
        return None
    out: Dict[str, Dict[str, str]] = {}
    seen_ids = set()
    for path, item in paths.items():
        if type(path) is not str or not path or len(path) > 2048 \
                or not _openapi_path_ok(path):
            return None
        if item is None:
            item = {}
        if type(item) is not dict:
            return None
        ops: Dict[str, str] = {}
        for key, value in item.items():
            if type(key) is not str:
                return None
            if key in _OPENAPI_METHODS:
                if type(value) is not dict:
                    return None
                operation_id = value.get("operationId", "")
                if operation_id is None:
                    operation_id = ""
                if type(operation_id) is not str \
                        or len(operation_id) > 512 \
                        or _unsafe_text(operation_id):
                    return None
                if operation_id:
                    if operation_id in seen_ids:
                        return None
                    seen_ids.add(operation_id)
                ops[key] = operation_id
            elif key in ("summary", "description"):
                if type(value) is not str or len(value) > 4096 \
                        or _unsafe_text(value):
                    return None
            elif key == "parameters":
                if type(value) is not list or len(value) > 256 \
                        or any(type(entry) is not dict for entry in value):
                    return None
            elif key == "servers":
                if type(value) is not list or len(value) > 64 \
                        or any(type(entry) is not dict for entry in value):
                    return None
            elif key.startswith("x-") and len(key) <= 128:
                continue
            else:
                # $ref (unresolved here), uppercase/unknown methods and
                # any other key would silently lose operations.
                return None
        out[path] = ops
    return out
