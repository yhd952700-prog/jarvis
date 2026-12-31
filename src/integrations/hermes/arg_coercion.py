"""Tool-argument type coercion, adapted for Jarvis from Hermes Agent.

Provenance
----------
Upstream project : NousResearch/hermes-agent
Upstream commit  : f475d8c5e7f7a21dfeaa53317d5c4215e6bcc785
Upstream path    : tools/arg_coercion.py
License          : MIT, Copyright (c) 2025 Nous Research
                   (full text in THIRD_PARTY_NOTICES.md beside this package)
Upstream NOTICE  : none present at repository root at the pinned commit.

What was ported (behaviour, re-implemented for Jarvis; no upstream code
copied verbatim and no upstream code executed): schema-guided repair of
string-typed values a model emitted against a tool's JSON Schema --
"42" for integer, "true" for boolean, JSON-encoded strings for
arrays/objects, a bare scalar where an array is expected (wrapped),
"null" for a nullable field. Conservative: the original is kept
whenever a repair is not unambiguous, so schema validation still
rejects genuinely wrong arguments.

Jarvis adaptations (modification record, core fusion 2026-12-19):
  * Pure function over (schema, args); no registry lookup, no logging of
    argument values (credential guard), standard library only.
  * Approval boundary: the chat dispatch path
    (src/ai/jarvis.py ``_execute_tool``) coerces BEFORE the permission /
    approval gate, so the approver and the approval fingerprint see
    exactly the arguments that will execute; the registry
    (src/ai/tool_registry.py) re-applies the same idempotent coercion
    before permission/schema validation for non-chat callers. Coercion
    never adds or drops fields, never touches undeclared fields
    (``vault_ref`` included -- injected secrets are added after the
    gate and are never coerced), and enum / additionalProperties /
    required checks still run afterwards unchanged.
  * The input dict is never mutated (chat串话 / async guard); a new
    dict is returned. JSON-string parsing is length-capped so a huge
    model string cannot turn coercion into a memory sink.
"""

from __future__ import annotations

import copy
import json
import math
import re
from typing import Any, Mapping, Optional

MAX_JSON_STRING_CHARS = 100_000

_INT_RE = re.compile(r"^[+-]?\d+$")
_TRUE_WORDS = {"true", "yes", "on", "1"}
_FALSE_WORDS = {"false", "no", "off", "0"}


_TYPE_NAMES = {"string", "integer", "number", "boolean", "array",
               "object", "null"}


def _schema_types(spec: Mapping[str, Any], _seen=None, _depth=0) -> list:
    # Cyclic / deeply nested schemas are shape garbage: no types,
    # so the value is never reinterpreted (schema-check).
    if _depth > 16:
        return []
    seen = _seen if _seen is not None else set()
    if id(spec) in seen:
        return []
    seen = seen | {id(spec)}
    # Exact shapes only (argument-check): evil subclasses never get
    # their strip/lower/get/items hooks run.
    declared = spec.get("type")
    if type(declared) is str:
        name = declared.strip().lower()
        return [name] if name in _TYPE_NAMES else []
    if type(declared) is list:
        return [t.strip().lower() for t in declared
                if type(t) is str and t.strip().lower() in _TYPE_NAMES]
    types: list = []
    for key in ("anyOf", "oneOf"):
        branches = spec.get(key)
        if type(branches) is list:
            for branch in branches[:64]:
                if type(branch) is dict:
                    types.extend(_schema_types(branch, seen, _depth + 1))
    if spec.get("nullable") is True and "null" not in types:
        types.append("null")
    return types


def _coerce_scalar(value: str, expected: str) -> Any:
    """Coerced value, or the original string when not unambiguous."""
    text = value.strip()
    if expected == "integer":
        if _INT_RE.match(text):
            try:
                return int(text)
            except ValueError:
                return value
        return value
    if expected == "number":
        if "_" in text:  # float() accepts 1_000; a model string is not
            return value
        try:
            number = float(text)
        except ValueError:
            return value
        return number if math.isfinite(number) else value
    if expected == "boolean":
        lowered = text.lower()
        if lowered in _TRUE_WORDS:
            return True
        if lowered in _FALSE_WORDS:
            return False
        return value
    if expected == "null":
        return None if text.lower() == "null" else value
    return value


def _coerce_json_string(value: str, expected: str) -> Any:
    if len(value) > MAX_JSON_STRING_CHARS:
        return value
    # Over-deep JSON is never repaired into a structure later dumps
    # or validation would recursion-crash on (argument-check).
    depth = 0
    in_string = False
    escaped = False
    for char in value:
        if in_string:
            if escaped:
                escaped = False
            elif char == "\\":
                escaped = True
            elif char == '"':
                in_string = False
        elif char == '"':
            in_string = True
        elif char in "[{":
            depth += 1
            if depth > 64:
                return value
        elif char in "]}":
            depth -= 1
    text = value.strip()
    if not text.startswith(("[", "{")):
        return value

    def _reject_constant(name):
        raise ValueError(name)

    try:
        # NaN/Infinity are not JSON; never repair into a non-finite.
        parsed = json.loads(text, parse_constant=_reject_constant)
    except (ValueError, RecursionError):
        return value
    if expected == "array" and isinstance(parsed, list):
        return parsed
    if expected == "object" and isinstance(parsed, dict):
        return parsed
    return value


def _coerce_value(value: Any, spec: Mapping[str, Any], _depth=0) -> Any:
    if _depth > 32:
        return value
    types = _schema_types(spec)
    if not types or "string" in types:
        return value  # already valid as a string; never reinterpret
    if value is None:
        return value
    if type(value) is str:
        for expected in types:
            if expected in ("array", "object"):
                coerced = _coerce_json_string(value, expected)
                if coerced is not value:
                    return _coerce_container(coerced, spec, expected, _depth)
            else:
                coerced = _coerce_scalar(value, expected)
                if coerced is not value:
                    return coerced
        if "array" in types:
            # Bare scalar where an array is expected: wrap (upstream rule).
            return [_coerce_items(value, spec, _depth)]
        return value
    if type(value) in (list, tuple) and "array" in types:
        return _coerce_container(list(value), spec, "array", _depth)
    if type(value) is dict and "object" in types:
        return _coerce_container(dict(value), spec, "object", _depth)
    return value


def _coerce_items(value: Any, spec: Mapping[str, Any], _depth=0) -> Any:
    items = spec.get("items")
    if type(items) is dict:
        return _coerce_value(value, items, _depth + 1)
    return value


def _coerce_container(value: Any, spec: Mapping[str, Any], expected: str, _depth=0) -> Any:
    if expected == "array" and type(value) is list:
        return [_coerce_items(item, spec, _depth) for item in value]
    if expected == "object" and type(value) is dict:
        properties = spec.get("properties")
        if type(properties) is dict:
            return {
                key: (
                    _coerce_value(item, properties[key], _depth + 1)
                    if type(properties.get(key)) is dict
                    else item
                )
                for key, item in value.items()
                if type(key) is str
            }
    return value


def coerce_tool_args(
    schema: Optional[Mapping[str, Any]], args: Mapping[str, Any]
) -> dict:
    """Return a new args dict with schema-guided string repairs applied.

    Undeclared fields pass through untouched; the input is not mutated.
    """
    if type(args) is dict:
        plain = dict(args)
    elif isinstance(args, dict):
        # Evil subclass: plain copy via unbound access, hooks
        # never run (argument-check).
        plain = dict(dict.items(args))
    else:
        return {}
    # Only exact text keys are argument names; a container key is
    # garbage and drops instead of riding to the executor.
    plain = {k: v for k, v in plain.items() if type(k) is str}
    # Deep copy: nested undeclared values must not alias the input.
    # An undeepcopyable value fails closed (no args) rather than
    # aliasing the caller's input.
    try:
        result = copy.deepcopy(plain)
    except Exception:
        return {}
    if type(schema) is not dict:
        return result
    properties = schema.get("properties")
    if type(properties) is not dict:
        return result
    for key, value in list(result.items()):
        spec = properties.get(key)
        if type(spec) is dict:
            result[key] = _coerce_value(value, spec)
    return result
