"""Pitch boundary validation (pitch-sweep 2026-12-26).

Single authority for "is this a pitch" at product boundaries:
a MIDI pitch is an int in ``[0, 127]`` and a transpose shift
is an int in ``[-127, 127]`` semitones. The traps this kills:
a malformed pitch byte (>=128, not a MIDI data byte) that
transpose-by-negative silently rewrote into valid-looking
bytes, and JSON ``true`` accepted as a +1 semitone shift at
the gateway. Bool is never a pitch or a shift; floats (even
integral, NaN, Inf), numeric strings and junk refuse as
``None`` so callers fail closed instead of guessing.
"""
from __future__ import annotations

from typing import Any, Optional

PITCH_LOW = 0
PITCH_HIGH = 127
SEMITONES_LOW = -127
SEMITONES_HIGH = 127


def _strict_int(value: Any) -> Optional[int]:
    if isinstance(value, bool) or not isinstance(value, int):
        return None
    if type(value).__name__ in ("bool_", "bool8"):
        return None
    return value


def midi_pitch_or_none(value: Any) -> Optional[int]:
    """MIDI pitch if a strict int in ``[0, 127]``, else ``None``."""
    number = _strict_int(value)
    if number is None or number < PITCH_LOW or number > PITCH_HIGH:
        return None
    return number


def semitones_or_none(value: Any) -> Optional[int]:
    """Transpose shift if a strict int in ``[-127, 127]``."""
    number = _strict_int(value)
    if (number is None or number < SEMITONES_LOW
            or number > SEMITONES_HIGH):
        return None
    return number


def transposed_pitch_or_none(pitch: Any, semitones: Any) -> Optional[int]:
    """Shifted pitch, or ``None`` if either side is invalid or
    the result leaves ``[0, 127]`` (never clamp, never wrap)."""
    base = midi_pitch_or_none(pitch)
    shift = semitones_or_none(semitones)
    if base is None or shift is None:
        return None
    return midi_pitch_or_none(base + shift)
