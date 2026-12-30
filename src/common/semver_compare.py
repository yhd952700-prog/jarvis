"""Semantic Versioning 2.0.0 parse/compare via semver (BSD-3-Clause).

Single exit point: strict SemVer parsing and precedence comparison
delegate to the mature ``semver`` library (python-semver,
BSD-3-Clause, Copyright 2013 Konstantine Rybnikov) instead of
hand-written version splitting at call sites. Added 2026-12-30
patrol takeover87; verified by real install/run (3.2.2 isolated
target, LICENSE.txt read). Fail-closed pitfalls measured upstream
and blocked here: ``Version.parse`` raises ValueError on anything
non-strict -- a leading ``v``, partial ``1.2``, leading zeros, and
surrounding whitespace are all invalid SemVer and must not be
silently normalised into a release decision; build metadata is
ignored for precedence (``1.0.0+a`` == ``1.0.0+b``). Garbage
returns None, never a guessed ordering. PEP 440 versions stay
with packaging; this exit is SemVer only, no dual authority.
"""
from __future__ import annotations

_MAX_CHARS = 256


def _parse(value: object):
    if type(value) is not str or not value or len(value) > _MAX_CHARS:
        return None
    if value != value.strip():
        return None
    try:
        from semver import Version
    except Exception:
        return None
    try:
        return Version.parse(value)
    except Exception:
        return None


def parse_semver(value: object) -> dict | None:
    """Strict SemVer string -> plain parts dict, or None."""
    parsed = _parse(value)
    if parsed is None:
        return None
    return {
        "major": parsed.major,
        "minor": parsed.minor,
        "patch": parsed.patch,
        "prerelease": parsed.prerelease,
        "build": parsed.build,
    }


def compare_semver(left: object, right: object) -> int | None:
    """SemVer precedence: -1/0/1, or None if either is garbage."""
    a = _parse(left)
    b = _parse(right)
    if a is None or b is None:
        return None
    if a < b:
        return -1
    if a > b:
        return 1
    return 0
