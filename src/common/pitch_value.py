"""Pitch boundary validation.

Single authority for "is this a pitch" at
product boundaries is the TS core
``pitch.value``
(sidecar/src/pitch-value-judgement.ts,
dual-engine 332 batch A): a MIDI pitch is
a strict int in ``[0, 127]``, a transpose
shift a strict int in ``[-127, 127]``
semitones, and a transposed pitch refuses
(never clamps/wraps) when either side is
invalid or the result leaves ``[0, 127]``.
The traps this kills: a malformed pitch
byte (>=128, not a MIDI data byte) that
transpose-by-negative silently rewrote
into valid-looking bytes, and JSON
``true`` accepted as a +1 semitone shift
at the gateway. Bool is never a pitch or
a shift; floats (even integral, NaN,
Inf), numeric strings and junk refuse as
``None`` so callers fail closed instead
of guessing.

This module keeps probes only (value kind
plus strict-int string; originals never
cross). Core unavailable reads fail
closed: ``None``, never a guessed pitch.
Former Python judgement deleted.
"""
from __future__ import annotations
from src.common.policy_value import NUMPY_BOOL_TYPE_NAMES

from typing import Any, Optional

PITCH_LOW = 0
PITCH_HIGH = 127
SEMITONES_LOW = -127
SEMITONES_HIGH = 127


def _fact(value: Any):
    """Probe: kind + strict-int string; verdict in TS."""
    if value is None:
        return {"kind": "none", "value": None}
    if isinstance(value, bool):
        return {"kind": "bool", "value": None}
    if type(value).__name__ in NUMPY_BOOL_TYPE_NAMES:
        return {"kind": "bool", "value": None}
    if type(value) is int:
        return {"kind": "value", "value": str(value)}
    return {"kind": "invalid", "value": None}


def _judge(method: str, params: dict) -> Optional[int]:
    from src.dual_engine.pitch_value_judgement import judge

    try:
        verdict = judge(method, "global_legacy", params)
    except Exception:
        return None
    pitch = verdict.get("pitch") if isinstance(
        verdict, dict) else None
    if isinstance(pitch, str):
        try:
            return int(pitch)
        except ValueError:
            return None
    return None


def midi_pitch_or_none(value: Any) -> Optional[int]:
    """MIDI pitch if a strict int in ``[0, 127]``, else ``None``."""
    return _judge("midi_pitch", {"value": _fact(value)})


def semitones_or_none(value: Any) -> Optional[int]:
    """Transpose shift if a strict int in ``[-127, 127]``."""
    return _judge("semitones", {"value": _fact(value)})


def transposed_pitch_or_none(pitch: Any, semitones: Any) -> Optional[int]:
    """Shifted pitch, or ``None`` if either side is invalid or
    the result leaves ``[0, 127]`` (never clamp, never wrap)."""
    return _judge("transposed_pitch", {
        "pitch": _fact(pitch), "semitones": _fact(semitones)})
