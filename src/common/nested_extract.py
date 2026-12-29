"""Nested-data extraction single exit, backed by glom (BSD-3-Clause).

glom is the sole authority for path-based extraction from nested
dict/list structures (``a.b.*.c``); callers must not hand-roll
nested .get() chains for this. Fail-closed: any bad path/spec or
missing target returns the default (None unless given), never raises.
"""
from __future__ import annotations

from typing import Any

from glom import Coalesce, GlomError, glom

__all__ = ["extract_path", "extract_many"]


def extract_path(data: Any, path: str, default: Any = None) -> Any:
    if not isinstance(path, str) or not path.strip():
        return default
    try:
        return glom(data, Coalesce(path, default=default))
    except (GlomError, TypeError, ValueError, KeyError, IndexError, AttributeError):
        return default


def extract_many(data: Any, spec: dict) -> dict | None:
    if not isinstance(spec, dict) or not spec:
        return None
    if any(not isinstance(k, str) or not isinstance(v, str) or not v.strip()
           for k, v in spec.items()):
        return None
    try:
        return {k: glom(data, Coalesce(v, default=None)) for k, v in spec.items()}
    except (GlomError, TypeError, ValueError, KeyError, IndexError, AttributeError):
        return None
