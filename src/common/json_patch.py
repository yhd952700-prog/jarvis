"""JSON Patch (RFC 6902) single exit, backed by jsonpatch (BSD-3-Clause).

jsonpatch is the sole authority for making/applying RFC 6902 patches
in Jarvis; callers must not import jsonpatch elsewhere and must not
hand-roll patch application. deepdiff (data_diff) stays the diff
*report* authority; this exit only makes/applies standard patches.
Fail-closed: non-JSON-like input, malformed patch, failed test op or
oversized patch returns None, never raises, never mutates the input.
Daily entry: text-tools json-patch (wiring26); real-backend
click still owed until cutover.
"""
from __future__ import annotations

import copy

import jsonpatch

__all__ = ["apply_json_patch", "make_json_patch"]

_MAX_OPS = 10_000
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


def make_json_patch(source: object, target: object) -> list | None:
    """RFC 6902 patch turning source into target, or None."""
    if not _json_like(source) or not _json_like(target):
        return None
    try:
        patch = jsonpatch.make_patch(source, target).patch
    except Exception:
        return None
    if not isinstance(patch, list) or len(patch) > _MAX_OPS:
        return None
    return patch


def apply_json_patch(document: object, patch: object) -> object | None:
    """New document with patch applied, or None. Input not mutated."""
    if not _json_like(document):
        return None
    if not isinstance(patch, list) or len(patch) > _MAX_OPS:
        return None
    for op in patch:
        if not isinstance(op, dict):
            return None
        if not isinstance(op.get("op"), str) or not isinstance(op.get("path"), str):
            return None
        if not _json_like(op):
            return None
    try:
        return jsonpatch.apply_patch(copy.deepcopy(document), patch)
    except Exception:
        return None
