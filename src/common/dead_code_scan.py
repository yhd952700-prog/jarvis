"""Dead-code scan via vulture (MIT).

Single exit point: unused-code detection delegates to the mature
``vulture`` library (MIT, Copyright (c) 2012-2020 Jendrik Seipp)
instead of hand-written AST name-counting at call sites. Added
2026-12-30 patrol takeover80; verified by real install/run (2.16
isolated target, LICENSE.txt read). No transitive deps on py>=3.11.
Fail-closed pitfalls measured upstream and blocked here: ``scan``
silently returns no findings on syntax errors / null bytes (a fake
"no dead code" green), crashes on non-str input, and ``scavenge``
on a missing path exits the process -- so this exit only accepts an
in-memory {filename: source} mapping, pre-validates every source
with ``ast.parse``, and returns None on any garbage, never a
partial or empty-but-wrong list. Findings are candidates for the
delete-old proof flow, not deletion authority by themselves.
"""
from __future__ import annotations

import ast

_MAX_FILES = 2_000
_MAX_CHARS = 2_000_000


def _lib():
    try:
        from vulture import Vulture
    except Exception:
        return None
    return Vulture


def scan_dead_code(sources: object, min_confidence: object = 60):
    """Unused-code candidates from {filename: source}; None on garbage.

    Each finding: {"file", "name", "kind", "line", "confidence"}.
    """
    if type(sources) is not dict or len(sources) > _MAX_FILES:
        return None
    if type(min_confidence) is not int or not 0 <= min_confidence <= 100:
        return None
    total = 0
    for name, text in sources.items():
        if type(name) is not str or not name or type(text) is not str:
            return None
        total += len(text)
        if total > _MAX_CHARS:
            return None
        try:
            ast.parse(text, filename=name)
        except (SyntaxError, ValueError, MemoryError, RecursionError):
            return None
    cls = _lib()
    if cls is None:
        return None
    try:
        vulture = cls()
        for name, text in sources.items():
            vulture.scan(text, name)
        items = vulture.get_unused_code(min_confidence=min_confidence)
    except Exception:
        return None
    return [
        {
            "file": str(item.filename),
            "name": item.name,
            "kind": item.typ,
            "line": item.first_lineno,
            "confidence": item.confidence,
        }
        for item in items
    ]
