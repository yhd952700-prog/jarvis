"""Harmony boundary validation (harmony-sweep 2026-12-26).

Single authority for "is the sustain pedal down" at product
boundaries: controller 64 with a strict int value in 0..127,
down at 64 or above and up below it, nothing else. Bool,
floats (even integral, NaN, Inf), numeric strings and junk
refuse as ``None`` so callers fail closed instead of
guessing. The parse judgement itself stays in the TS midi
core, which holds pedal-down note-offs until the pedal
lifts on that channel instead of ending a sounding chord
at key release.
"""
from __future__ import annotations

from typing import Any, Optional

SUSTAIN_PEDAL_CONTROLLER = 64
_PEDAL_DOWN_MIN = 64


def _strict_int(value: Any) -> Optional[int]:
    if isinstance(value, bool) or not isinstance(value, int):
        return None
    if type(value).__name__ in ("bool_", "bool8"):
        return None
    return value


def sustain_pedal_down_or_none(
    controller: Any,
    value: Any,
) -> Optional[bool]:
    """Pedal state if ``controller`` is CC64 and ``value``
    is a strict int in 0..127: down at >=64, up below."""
    number = _strict_int(controller)
    level = _strict_int(value)
    if number is None or level is None:
        return None
    if number != SUSTAIN_PEDAL_CONTROLLER:
        return None
    if level < 0 or level > 127:
        return None
    return level >= _PEDAL_DOWN_MIN
