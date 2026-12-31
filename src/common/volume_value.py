"""Volume boundary validation.

Single authority for "how loud is this" at
audio boundaries is the TS core
``volume.value``
(sidecar/src/volume-value-judgement.ts,
dual-engine 331 batch A): amplitude clamps
to ``[-1, 1]``, a volume setting is finite
and in ``[low, high]`` (explicit 0 mute
kept), and RMS loudness of a chunk with any
non-finite/bool/junk sample reads as silence
0.0. The traps this kills: a NaN RMS whose
``rms < MIN_RMS`` check is False, so a
corrupt recording bypassed the voiceprint/
wake "too quiet" gates; Inf or huge samples
whose square overflowed to Inf and read as
maximum loudness (VAD speech, gate pass).
Finite RMS scales by max-abs before
squaring, so huge/tiny amplitudes neither
overflow to Inf nor underflow to 0. Bool is
never a volume.

This module keeps probes only (value kind
plus float() repr string per sample;
default/low/high as float repr facts;
originals never cross). Core unavailable
reads fail closed: the caller's safe
default, silence for RMS, never a fabricated
loudness. Former Python judgement deleted.
"""
from __future__ import annotations
from src.common.policy_value import NUMPY_BOOL_TYPE_NAMES

from decimal import Decimal
from fractions import Fraction

from typing import Any, Iterable, Optional


def _fact(value: Any):
    """Probe: kind + float() repr string; verdict in TS."""
    if value is None:
        return {"kind": "none", "value": None}
    if isinstance(value, bool):
        return {"kind": "bool", "value": None}
    if type(value).__name__ in NUMPY_BOOL_TYPE_NAMES or (
            type(value).__module__ == "numpy"
            and type(value).__name__ == "bool"):
        return {"kind": "bool", "value": None}
    if type(value).__module__ == "numpy" and type(value).__name__ in (
            "float16", "float32", "float64",
            "int8", "int16", "int32", "int64",
            "uint8", "uint16", "uint32", "uint64"):
        # Exact numpy scalars are the audio data plane's numbers
        # (ci-orphan-cluster38: float32 samples probed invalid,
        # every voice chunk read as silence in CI).
        try:
            return {"kind": "value", "value": repr(float(value))}
        except (TypeError, ValueError, OverflowError):
            return {"kind": "invalid", "value": None}
    if type(value) not in (int, float, str, Decimal, Fraction):
        return {"kind": "invalid", "value": None}
    try:
        return {"kind": "value", "value": repr(float(value))}
    except (TypeError, ValueError, OverflowError):
        return {"kind": "invalid", "value": None}


def _float_fact(value: Any):
    """Probe: typed float repr fact for default/low/high.

    A junk default probes invalid; the core
    refuses and the caller re-raises its own
    ``float(default)`` error, as before.
    """
    try:
        return {"kind": "float", "value": repr(float(value))}
    except (TypeError, ValueError, OverflowError):
        return {"kind": "invalid", "value": None}


def _judge(method: str, params: dict) -> Optional[float]:
    from src.dual_engine.volume_value_judgement import judge

    try:
        verdict = judge(method, "global_legacy", params)
    except Exception:
        return None
    volume = verdict.get("volume") if isinstance(
        verdict, dict) else None
    if isinstance(volume, str):
        try:
            return float(volume)
        except ValueError:
            return None
    return None


def clamped_amplitude(value: Any, *, default: float = 0.0) -> float:
    """Sample amplitude clamped to ``[-1, 1]``; invalid -> ``default``.

    Only finite out-of-range values clamp (full-scale clipping);
    NaN/Inf/bool/junk land on the safe default, never full volume.
    """
    volume = _judge("clamped_amplitude", {
        "value": _fact(value), "default": _float_fact(default)})
    return float(default) if volume is None else volume


def volume_or_default(
    value: Any, default: float, *, low: float = 0.0, high: float = 1.0
) -> float:
    """Volume setting if finite and in ``[low, high]``, else ``default``.

    Explicit 0 (mute) is preserved; an invalid stored/submitted
    volume lands on the shipped default, never silently on mute
    or maximum.
    """
    volume = _judge("volume_or_default", {
        "value": _fact(value), "default": _float_fact(default),
        "low": _float_fact(low), "high": _float_fact(high)})
    return float(default) if volume is None else volume


def rms_volume(samples: Iterable[Any]) -> float:
    """RMS loudness of a sample chunk; corrupt chunk -> 0.0 silence.

    Any non-finite/bool/junk sample makes the whole chunk read as
    silence, so loudness gates reject it instead of passing it as
    loud. Finite samples are scaled by max-abs before squaring,
    so huge/tiny amplitudes neither overflow to Inf nor underflow
    to 0. Empty chunk is silence.
    """
    if type(samples).__module__ == "numpy" \
            and type(samples).__name__ == "ndarray":
        # Voice chunks arrive as float32 ndarrays; exact 1-D
        # numeric arrays snapshot to Python numbers (same
        # shape as audio_value.wav_samples_or_raise).
        if samples.ndim != 1 or samples.dtype.kind not in "fiu":
            return 0.0
        samples = samples.tolist()
    if type(samples) not in (list, tuple):
        return 0.0
    facts = [_fact(sample) for sample in samples]
    # Any junk/non-finite sample reads as silence (TS verdict);
    # probe facts already classify it, so a long clip never has
    # to ship every sample to learn that.
    import math

    for fact in facts:
        if fact["kind"] != "value" or not math.isfinite(
                float(fact["value"])):
            return 0.0
    # Judge in blocks: one fact per sample over IPC blew the
    # payload cap at ~22k samples, so a normal 2s/16k voiceprint
    # clip (32000 samples) read as silence and was rejected as
    # too quiet (CI 52942131630). TS still judges each block's
    # RMS; combining block RMS values is data-plane arithmetic,
    # scaled by the loudest block so huge amplitudes cannot
    # overflow the square.
    blocks = []
    for start in range(0, len(facts), 4000):
        block = facts[start:start + 4000]
        volume = _judge("rms", {"samples": block})
        if volume is None:
            return 0.0
        blocks.append((len(block), volume))
    if not blocks:
        return 0.0
    loudest = max(volume for _, volume in blocks)
    if loudest == 0.0:
        return 0.0
    total = sum(count for count, _ in blocks)
    return loudest * math.sqrt(
        sum(count * (volume / loudest) ** 2
            for count, volume in blocks) / total)
