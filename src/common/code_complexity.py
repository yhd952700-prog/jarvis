"""Cyclomatic complexity via radon (MIT).

Single exit point: complexity measurement delegates to the mature
``radon`` library (MIT, Copyright (c) 2012-2017 Michele Lacchia)
instead of hand-written branch counting at call sites. Added
2026-12-30 patrol takeover85; verified by real install/run (6.0.1
isolated target, LICENSE read). Transitive: mando, colorama, six.
Fail-closed pitfalls measured upstream and blocked here: ``cc_visit``
raises SyntaxError on broken source (a crash, not a finding) and
returns [] for empty/module-level code (indistinguishable from
"simple") -- so this exit only accepts an in-memory
{filename: source} mapping, pre-validates every source with
``ast.parse``, and returns None on any garbage, never a partial
list. Findings are candidates for the refactor/delete-old proof
flow, not deletion authority by themselves.
"""
from __future__ import annotations

import ast

_MAX_FILES = 2_000
_MAX_CHARS = 2_000_000


def _lib():
    try:
        from radon.complexity import cc_rank, cc_visit
    except Exception:
        return None
    return cc_visit, cc_rank


def scan_complexity(sources: object):
    """Complexity findings from {filename: source}; None on garbage.

    Each finding: {"file", "name", "complexity", "line", "rank"}.
    """
    if type(sources) is not dict or len(sources) > _MAX_FILES:
        return None
    lib = _lib()
    if lib is None:
        return None
    cc_visit, cc_rank = lib
    findings = []
    total = 0
    for filename, source in sources.items():
        if type(filename) is not str or not filename:
            return None
        if type(source) is not str:
            return None
        total += len(source)
        if total > _MAX_CHARS:
            return None
        try:
            ast.parse(source)
            blocks = cc_visit(source)
        except Exception:
            return None
        for block in blocks:
            findings.append(
                {
                    "file": filename,
                    "name": block.name,
                    "complexity": block.complexity,
                    "line": block.lineno,
                    "rank": cc_rank(block.complexity),
                }
            )
    findings.sort(key=lambda f: (-f["complexity"], f["file"], f["line"]))
    return findings
