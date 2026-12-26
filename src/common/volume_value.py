"""Volume boundary validation (volume-sweep 2026-12-26).

Single authority for "how loud is this" at audio boundaries:
sample amplitude in ``[-1, 1]``, a volume setting in ``[0, 1]``,
and RMS loudness of a sample chunk. The traps this kills: a NaN
RMS whose ``rms < MIN_RMS`` check is False, so a corrupt
recording bypassed the voiceprint/wake "too quiet" gates; Inf or
huge samples whose square overflowed to Inf and read as maximum
loudness (VAD speech, gate pass); NaN samples reaching the PCM16
int cast, which is platform-dependent and warns. Non-finite
volume reads as silence (0.0), fail-closed; finite loudness is
computed with max-abs scaling so the square never overflows or
underflows. Bool is never a volume.
"""
from __future__ import annotations

import math
from typing import Any, Iterable, Optional


def _finite(value: Any) -> Optional[float]:
    if isinstance(value, bool) or value is None:
        return None
    if type(value).__name__ in ("bool_", "bool8"):
        return None
    try:
        number = float(value)
    except (TypeError, ValueError, OverflowError):
        return None
    return number if math.isfinite(number) else None


def clamped_amplitude(value: Any, *, default: float = 0.0) -> float:
    """Sample amplitude clamped to ``[-1, 1]``; invalid -> ``default``.

    Only finite out-of-range values clamp (full-scale clipping);
    NaN/Inf/bool/junk land on the safe default, never full volume.
    """
    number = _finite(value)
    if number is None:
        return float(default)
    return max(-1.0, min(1.0, number))


def volume_or_default(
    value: Any, default: float, *, low: float = 0.0, high: float = 1.0
) -> float:
    """Volume setting if finite and in ``[low, high]``, else ``default``.

    Explicit 0 (mute) is preserved; an invalid stored/submitted
    volume lands on the shipped default, never silently on mute
    or maximum.
    """
    number = _finite(value)
    if number is None or number < low or number > high:
        return float(default)
    return number


def rms_volume(samples: Iterable[Any]) -> float:
    """RMS loudness of a sample chunk; corrupt chunk -> 0.0 silence.

    Any non-finite/bool/junk sample makes the whole chunk read as
    silence, so loudness gates reject it instead of passing it as
    loud. Finite samples are scaled by max-abs before squaring,
    so huge/tiny amplitudes neither overflow to Inf nor underflow
    to 0. Empty chunk is silence.
    """
    values = []
    for sample in samples:
        number = _finite(sample)
        if number is None:
            return 0.0
        values.append(number)
    if not values:
        return 0.0
    scale = max(abs(v) for v in values)
    if scale == 0.0:
        return 0.0
    mean_square = math.fsum((v / scale) ** 2 for v in values) / len(values)
    return scale * math.sqrt(mean_square)
