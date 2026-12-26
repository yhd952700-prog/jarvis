"""Rhythm boundary validation (rhythm-sweep 2026-12-26).

Single authority for "is this a rhythm" at product
boundaries: an SMF time signature is the 4-byte meta payload
``nn dd cc bb`` -- beats per bar, denominator exponent (the
denominator is ``2 ** dd``), MIDI clocks per metronome
click, and 32nd notes per quarter note. Zero beats, zero
clocks or zero 32nds is not a rhythm and never validates;
bool, floats (even integral, NaN, Inf), numeric strings and
junk refuse as ``None`` so callers fail closed instead of
guessing. The parse judgement itself stays in the TS midi
core, which refuses malformed time-signature events the
same way instead of silently ignoring them.
"""
from __future__ import annotations

from typing import Any, Optional

# SMF default when no time-signature event is written: 4/4.
DEFAULT_TIME_SIGNATURE = (4, 2, 24, 8)


def _byte(value: Any, low: int) -> Optional[int]:
    if isinstance(value, bool) or not isinstance(value, int):
        return None
    if type(value).__name__ in ("bool_", "bool8"):
        return None
    if value < low or value > 0xFF:
        return None
    return value


def time_signature_or_none(
    numerator: Any,
    denominator_exponent: Any,
    clocks_per_click: Any,
    thirty_seconds_per_quarter: Any,
) -> Optional[tuple[int, int, int, int]]:
    """Time signature ``(nn, dd, cc, bb)`` if every field is a
    strict byte and beats/clocks/32nds are never zero."""
    nn = _byte(numerator, 1)
    dd = _byte(denominator_exponent, 0)
    cc = _byte(clocks_per_click, 1)
    bb = _byte(thirty_seconds_per_quarter, 1)
    if nn is None or dd is None or cc is None or bb is None:
        return None
    return (nn, dd, cc, bb)


def time_signature_denominator(
        denominator_exponent: Any) -> Optional[int]:
    """Denominator note value ``2 ** dd`` for a strict byte
    exponent, else ``None``."""
    dd = _byte(denominator_exponent, 0)
    if dd is None:
        return None
    return 1 << dd
