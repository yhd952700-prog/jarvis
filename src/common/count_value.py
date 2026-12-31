"""Count boundary validation.

Single authority for "is this a usable count" at
external/storage boundaries is the TS core
``count.value``
(sidecar/src/count-value-judgement.ts,
dual-engine 329 batch A): a count is a finite,
non-negative integer, never bool; anything else
lands on the caller's default, and a count above
the SQLite INTEGER ceiling clamps to it. The
traps this kills: bare ``int(value or 0)``
letting negative token/task counts poison totals
and success rates, ``True`` counting as 1, and
``inf`` raising OverflowError from a malformed
provider/checkpoint payload.

This module keeps probes only (value kind plus
float() repr string; default as exact integer
decimal string, so the 2^63-1 ceiling crosses
IPC without double rounding; originals never
cross). Core unavailable reads fail closed: the
caller's safe default, never a fabricated count.
Former Python judgement deleted.
"""
from __future__ import annotations

from decimal import Decimal
from fractions import Fraction

from typing import Any

#: SQLite INTEGER ceiling; a larger "count" cannot be stored
#: or summed downstream and is malformed by construction.
MAX_COUNT = 2**63 - 1


def _fact(value: Any):
    """Probe: kind + float() repr string; verdict in TS."""
    if value is None:
        return {"kind": "none", "value": None}
    if isinstance(value, bool):
        return {"kind": "bool", "value": None}
    if type(value) not in (int, float, str, Decimal, Fraction):
        return {"kind": "invalid", "value": None}
    try:
        return {"kind": "value", "value": repr(float(value))}
    except (TypeError, ValueError, OverflowError):
        return {"kind": "invalid", "value": None}


def nonneg_int(value: Any, default: int = 0) -> int:
    """Count as int if finite and >= 0, else ``default``.

    Numeric strings convert (existing usage-field contract);
    float counts truncate toward zero as ``int()`` did;
    counts above MAX_COUNT clamp to it.
    """
    from src.dual_engine.count_value_judgement import judge

    try:
        verdict = judge("nonneg_int", "global_legacy", {
            "value": _fact(value),
            "default": {"kind": "int",
                        "value": str(int(default))},
        })
    except Exception:
        return int(default)
    count = verdict.get("count") if isinstance(
        verdict, dict) else None
    if isinstance(count, str):
        try:
            return int(count)
        except ValueError:
            return int(default)
    return int(default)
