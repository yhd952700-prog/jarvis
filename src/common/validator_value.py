"""Validator shape judgement sole authority (validator-check 20261226).

Structured-output plan validation and provider structured-output
parsing read model/caller shapes.  The worst readings were
fail-open: a list task name str()-ified into ``"['evil']"`` and
executed, ``True`` passed an integer field, NaN rode through as a
number, a nested ``inputs.x.space_id`` escaped the cross-Space
check, and a garbage schema crashed the parser.  This module only
judges shapes, fail-closed, delegating label/bounded judgement to
``catalog_value``/``policy_value`` and deep copy to ``crm_value``:
containers are never str()-ified, a bare string is one entry, and
garbage is refused, never repaired into a fake validated result.
Validation policy (what counts as an error) stays with callers.
"""
from __future__ import annotations

import json
import math
import unicodedata
from typing import Any, List, Optional

from .catalog_value import label_or_none
from .crm_value import crm_deep_copy
from .parse_value import parse_exact_text_or_none, parse_result_ok
from .policy_value import bounded_value_ok, strict_int

MAX_NAME = 200
MAX_DESCRIPTION = 4000
MAX_DEPENDS = 64
MAX_DEPEND_INDEX = 100000
MAX_TASKS = 1000
MAX_RESPONSE_TEXT = 1000000

_JSON_TYPES = {"string", "integer", "number", "boolean", "object",
               "array", "null"}


def required_text_or_none(value: Any, cap: int = MAX_NAME) -> Optional[str]:
    """Required single-line text; containers/numbers never repr."""
    return label_or_none(value, cap)


def optional_text_or_none(value: Any, cap: int = MAX_DESCRIPTION,
                          *, multiline: bool = False) -> Optional[str]:
    """Optional text: None/blank read "", garbage reads None."""
    if value is None:
        return ""
    if not isinstance(value, str):
        return None
    text = unicodedata.normalize("NFC", value).strip()
    if len(text) > cap:
        return None
    for ch in text:
        if unicodedata.category(ch).startswith("C") and not (
                multiline and ch in "\n\t"):
            return None
    return text


def depends_or_none(value: Any) -> Optional[List[Any]]:
    """Dependency list: bare str/int is one entry, deduped, judged."""
    if value is None:
        return []
    if isinstance(value, (str, int)) and not isinstance(value, bool):
        value = [value]
    if not isinstance(value, list) or len(value) > MAX_DEPENDS:
        return None
    out: List[Any] = []
    for item in value:
        if isinstance(item, str):
            label = label_or_none(item, MAX_NAME)
            if label is None:
                return None
            entry: Any = label
        else:
            index = strict_int(item)
            if index is None or not 0 <= index <= MAX_DEPEND_INDEX:
                return None
            entry = index
        if entry not in out:
            out.append(entry)
    return out


def inputs_or_none(value: Any) -> Optional[dict]:
    """Task inputs: bounded JSON object, deep-copied, no aliasing.

    NaN/Inf/bytes/sets/cycles are refused, never silently cleaned
    into a different plan than the model wrote.
    """
    if value is None:
        return {}
    if not isinstance(value, dict) or not bounded_value_ok(value):
        return None
    copied = crm_deep_copy(value)
    return copied if isinstance(copied, dict) else None


def max_tasks_or_none(value: Any) -> Optional[int]:
    """Plan size cap: a true int in range, never bool/float/str."""
    cap = strict_int(value)
    if cap is None or not 1 <= cap <= MAX_TASKS:
        return None
    return cap


def expected_space_or_none(value: Any) -> Optional[str]:
    """Expected Space id: blank/None read "", garbage reads None."""
    if value is None:
        return ""
    if isinstance(value, str) and not value.strip():
        return ""
    return label_or_none(value, MAX_NAME)


def strip_scope_fields(node: Any, scope_fields, expected: str,
                       _depth: int = 0) -> Optional[str]:
    """Walk inputs at any depth for scope fields.

    Returns the offending ``field=value`` label on a mismatch
    (fail-closed), else strips matching fields in place and
    returns None.  A nested ``inputs.x.space_id`` is the same
    cross-Space claim as a top-level one.
    """
    if _depth > 20:
        return "inputs.<too-deep>"
    if isinstance(node, dict):
        for field in list(node):
            if field in scope_fields:
                raw = node[field]
                text = raw.strip() if isinstance(raw, str) else None
                if text is None or (text and text != expected):
                    return f"inputs.{field}"
                del node[field]
            else:
                bad = strip_scope_fields(node[field], scope_fields,
                                         expected, _depth + 1)
                if bad:
                    return bad
    elif isinstance(node, list):
        for item in node:
            bad = strip_scope_fields(item, scope_fields, expected,
                                     _depth + 1)
            if bad:
                return bad
    return None


def _reject_constant(name: str):
    raise ValueError(f"non-JSON constant {name}")


def _reject_duplicates(pairs):
    out = {}
    for key, value in pairs:
        if key in out:
            raise ValueError("duplicate JSON key")
        out[key] = value
    return out


def parse_json_object(text: Any) -> Optional[dict]:
    """Strict JSON object from model text (fences tolerated).

    NaN/Infinity constants, non-object payloads and garbage text
    shapes read None -- never a half-parsed fake result.
    """
    exact = parse_exact_text_or_none(text, MAX_RESPONSE_TEXT)
    if exact is None:
        return None
    cleaned = exact.strip()
    if cleaned.startswith("```"):
        lines = cleaned.split("\n")
        start = 1 if lines[0].strip() == "```" else 0
        end = len(lines) - 1 if lines[-1].strip() == "```" else len(lines)
        cleaned = "\n".join(lines[start:end]).strip()
    brace = cleaned.find("{")
    if brace < 0:
        return None
    cleaned = cleaned[brace:]
    last = cleaned.rfind("}")
    if last < 0:
        return None
    try:
        parsed = json.loads(
            cleaned[:last + 1],
            parse_constant=_reject_constant,
            object_pairs_hook=_reject_duplicates)
    except (json.JSONDecodeError, ValueError, RecursionError):
        return None
    return parsed if parse_result_ok(parsed) else None


def schema_properties_or_none(schema: Any) -> Optional[dict]:
    """JSON-schema ``properties`` judged: dict of dicts, known types."""
    if schema is None:
        return {}
    if not isinstance(schema, dict):
        return None
    properties = schema.get("properties", {})
    if not isinstance(properties, dict) or len(properties) > 256:
        return None
    for name, spec in properties.items():
        if label_or_none(name, MAX_NAME) is None \
                or not isinstance(spec, dict):
            return None
        type_name = spec.get("type")
        if type_name is not None and type_name not in _JSON_TYPES:
            return None
    return properties


def value_matches_json_type(value: Any, type_name: Optional[str]) -> bool:
    """Strict JSON type match: bool is never integer/number."""
    if type_name is None:
        return True
    if type_name == "string":
        return isinstance(value, str)
    if type_name == "integer":
        return strict_int(value) is not None
    if type_name == "number":
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            return False
        return math.isfinite(value) if isinstance(value, float) \
            else abs(value) <= 10 ** 18
    if type_name == "boolean":
        return isinstance(value, bool)
    if type_name == "object":
        return isinstance(value, dict)
    if type_name == "array":
        return isinstance(value, list)
    if type_name == "null":
        return value is None
    return False
