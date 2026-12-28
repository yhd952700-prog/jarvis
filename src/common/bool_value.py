"""Boolean judgement.

Single authority for boolean normalization of
untyped values is the TS core ``bool.value``
(sidecar/src/bool-value-judgement.ts,
dual-engine 330 batch A): stored/config/safety
flags coerced with ``bool(value)`` read the
string ``"false"`` as True -- host allowlist
``allow_shell``, pump gate ``allow``, plugin
``approved``, audit ``verified``, CORS
``allow_credentials`` and channel/skill/budget
``enabled`` all turned ON; env switches spelled
``!= "0"`` had the same hole.  Filter params
keep their ``None``-default shape in
``filter_value.parse_bool_filter``, delegating
here.  Invalid/missing yields the caller's
default, so safety call sites fail closed by
passing ``False`` (approval-required sites pass
``True`` when the key is present).

This module keeps probes only (kind plus typed
fact: real bool, float() repr string for
numbers, sha256 of the strip+casefold word for
strings; originals never cross IPC).  Core
unavailable reads the caller's default, never
a fabricated verdict.  Former Python judgement
and word tables deleted.
"""
from __future__ import annotations

import hashlib
from typing import Any, Optional


def _fact(value: Any):
    """Probe: kind + typed fact; verdict in TS."""
    if value is None:
        return {"kind": "none", "value": None}
    # cors-check-b: exact types only -- evil str strip/casefold
    # and evil int __float__ hooks forged True verdicts.
    if type(value) is bool:
        return {"kind": "bool", "value": value}
    if type(value) is str:
        word = value.strip().casefold()
        digest = hashlib.sha256(
            word.encode("utf-8")).hexdigest()
        return {"kind": "word", "value": digest}
    if type(value) in (int, float):
        try:
            return {"kind": "number",
                    "value": repr(float(value))}
        except OverflowError:
            return {"kind": "invalid", "value": None}
    return {"kind": "invalid", "value": None}


def parse_bool_or_none(value: Any) -> Optional[bool]:
    """Boolean value, or None when missing/invalid.

    Accepts real bools, int/float 0/1, and the usual
    string spellings (case/whitespace-insensitive).
    Anything else -- including NaN, other numbers,
    containers -- is invalid.  Core unavailable
    also reads None (caller default), fail closed.
    """
    from src.dual_engine.bool_value_judgement import judge

    try:
        verdict = judge("parse_bool", "global_legacy", {
            "value": _fact(value),
        })
    except Exception:
        return None
    parsed = verdict.get("parsed") if isinstance(
        verdict, dict) else None
    return parsed if isinstance(parsed, bool) else None


def parse_bool(value: Any, default: bool = False) -> bool:
    """Boolean value, or ``default`` when missing/invalid."""
    parsed = parse_bool_or_none(value)
    return default if parsed is None else parsed


__all__ = ["parse_bool", "parse_bool_or_none"]
