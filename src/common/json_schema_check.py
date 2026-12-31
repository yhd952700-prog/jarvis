"""JSON Schema validation single exit (paste-in, never fetched).

Backed by jsonschema (MIT, locked 4.26.0, declared dependency
already the JSON Schema validation authority for the
dual-engine IPC contract in src.dual_engine.protocol) used
directly as a library -- no validator reimplemented here.
patrol-entry-wiring16 lands this exit plus the text-tools
``json-schema`` entry so Hughes can paste a supplier/API JSON
payload with its schema and see pass/fail with error paths
(real-backend cutover still owed).

An invalid payload is a result (``valid: False`` with bounded
errors), not an exception.  Bad JSON, a bad schema, an
oversized schema, or an unresolvable ``$ref`` (remote refs are
never fetched) return ``None`` fail-closed.  Missing library
raises ImportError upstream (honest 503).
"""
from __future__ import annotations

import json
from typing import Any, Dict, Optional

_MAX_TEXT = 100000  # aligns text-tools request cap
_MAX_SCHEMA = 50000  # serialised schema cap
_MAX_ERRORS = 20
_MAX_MESSAGE = 300

__all__ = ["validate_json_schema"]


def validate_json_schema(
        text: object, schema: object) -> Optional[Dict[str, Any]]:
    """Validate pasted JSON against ``schema``, or ``None``."""
    if type(text) is not str or not 0 < len(text) <= _MAX_TEXT:
        return None
    if type(schema) not in (dict, bool):
        return None
    try:
        if len(json.dumps(schema)) > _MAX_SCHEMA:
            return None
        instance = json.loads(text)
    except (TypeError, ValueError, RecursionError):
        return None

    # b28: caller schema pattern / patternProperties keys go
    # straight into re inside jsonschema and hung on
    # catastrophic shapes; judge every regex in schema
    # position with the schema authority before validating.
    # Data positions (enum/const/default, a property merely
    # named "pattern") are not regexes and stay unjudged.
    from src.common.schema_value import catastrophic_pattern

    def _bad_regex(pat: object) -> bool:
        return type(pat) is not str or len(pat) > 2000 \
            or catastrophic_pattern(pat)

    stack = [schema]
    while stack:
        node = stack.pop()
        if type(node) is not dict:
            continue
        for key, item in node.items():
            if key == "pattern":
                if _bad_regex(item):
                    return None
            elif key == "patternProperties" and type(item) is dict:
                if any(_bad_regex(pat) for pat in item):
                    return None
                stack.extend(item.values())
            elif key in ("properties", "$defs", "definitions",
                         "dependentSchemas") \
                    and type(item) is dict:
                stack.extend(item.values())
            elif key in ("items", "additionalProperties",
                         "contains", "propertyNames", "not",
                         "if", "then", "else",
                         "unevaluatedItems",
                         "unevaluatedProperties",
                         "additionalItems", "contentSchema"):
                stack.append(item)
            elif key in ("allOf", "anyOf", "oneOf",
                         "prefixItems") and type(item) is list:
                stack.extend(item)

    from jsonschema import Draft202012Validator
    from jsonschema.exceptions import SchemaError

    try:
        Draft202012Validator.check_schema(schema)
        validator = Draft202012Validator(schema)
        found = sorted(
            validator.iter_errors(instance),
            key=lambda e: [str(p) for p in e.absolute_path])
    except SchemaError:
        return None
    except Exception:  # noqa: BLE001 - unresolvable $ref etc.
        return None
    errors = [{
        "path": ".".join(str(p) for p in err.absolute_path),
        "validator": str(err.validator),
        "message": str(err.message)[:_MAX_MESSAGE],
    } for err in found[:_MAX_ERRORS]]
    return {"valid": not found, "error_count": len(found),
            "errors": errors}
