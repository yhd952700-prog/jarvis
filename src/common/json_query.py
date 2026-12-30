"""JSON query (JMESPath) single exit, backed by jmespath (MIT).

jmespath is the sole authority for JMESPath querying in Jarvis;
callers must not import jmespath elsewhere and must not hand-roll
path/filter evaluation. nested_extract (glom) stays the nested
extraction authority; this exit only evaluates standard JMESPath
expressions. Fail-closed: non-JSON-like document, malformed or
oversized expression returns None, never raises. A query with no
match also returns None. Daily entry (workbench) is still owed --
this exit alone is not a user-facing completion.
"""
from __future__ import annotations

import jmespath

__all__ = ["query_json"]

_MAX_EXPR = 4_096
_MAX_DEPTH = 100


def _json_like(value: object, depth: int = 0) -> bool:
    if depth > _MAX_DEPTH:
        return False
    if value is None or isinstance(value, (str, bool, int, float)):
        return True
    if isinstance(value, list):
        return all(_json_like(v, depth + 1) for v in value)
    if isinstance(value, dict):
        return all(
            isinstance(k, str) and _json_like(v, depth + 1)
            for k, v in value.items()
        )
    return False


def query_json(expression: object, document: object) -> object | None:
    """JMESPath result for document, or None on any failure/no match."""
    if not isinstance(expression, str) or not expression:
        return None
    if len(expression) > _MAX_EXPR or not _json_like(document):
        return None
    try:
        result = jmespath.search(expression, document)
    except Exception:
        return None
    return result if _json_like(result) else None
