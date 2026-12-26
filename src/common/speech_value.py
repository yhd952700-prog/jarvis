"""Speech judgement authority (speech-sweep 2026-12-26).

Single place for the raw-number speech judgements that had no
authority: transcript segment bounds, recording chunk size,
barge-in / end-of-speech setting consumption, and diarization
speaker count. Bool/NaN/Inf/junk never pass as a judgement:
bounds and speaker count refuse (None), chunk size and settings
fall back to their shipped defaults, finite settings clamp to
their validated ranges. Already-safe surfaces stay where they
are: STT/subtitle/briefing/settings judgements in the TS cores,
TTS voice-name in timbre_value, speech rate in ratio_value,
amplitude in volume_value, sample rate in rate_value.
"""
from __future__ import annotations

import math
from typing import Any, Optional

#: Known-speaker cap for diarization; more speakers than this
#: use auto (-1). A huge count went straight to sherpa
#: num_clusters (unbounded clustering allocation).
MAX_KNOWN_SPEAKERS = 64

#: Recording chunk bounds (seconds); default is the shipped 0.1.
MIN_CHUNK_SECONDS = 0.01
MAX_CHUNK_SECONDS = 10.0
DEFAULT_CHUNK_SECONDS = 0.1


def _finite_number(value: Any) -> Optional[float]:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    try:
        number = float(value)
    except (OverflowError, ValueError):
        return None
    return number if math.isfinite(number) else None


def segment_bounds_or_none(start: Any, end: Any) -> Optional[tuple]:
    """Finite 0 <= start <= end segment bounds, else None.

    NaN bounds passed the old ``end < start`` gate (False for
    NaN) and landed in subtitles; negative/Inf bounds likewise.
    """
    start_value = _finite_number(start)
    end_value = _finite_number(end)
    if start_value is None or end_value is None:
        return None
    if start_value < 0.0 or end_value < start_value:
        return None
    return start_value, end_value


def chunk_seconds_or_default(value: Any) -> float:
    """Recording chunk seconds in [0.01, 10], else the 0.1 default.

    NaN/Inf crashed int() in chunking; zero/negative made
    1-sample chunks (unbounded chunk list).
    """
    number = _finite_number(value)
    if number is None or not MIN_CHUNK_SECONDS <= number <= MAX_CHUNK_SECONDS:
        return DEFAULT_CHUNK_SECONDS
    return number


def setting_seconds_or_default(
    value_ms: Any, *, default_ms: float, low_ms: float, high_ms: float
) -> float:
    """Voice setting milliseconds -> seconds, fail-safe.

    Production settings are TS-validated, but consumption must
    not trust an injected/mutated dict: NaN cooldown disabled
    echo protection, NaN interrupt threshold made barge-in
    unreachable, NaN silence threshold made end-of-speech
    never fire, junk crashed float(). Non-finite/junk/bool
    read as the default; finite values clamp to the validated
    range.
    """
    number = _finite_number(value_ms)
    if number is None:
        number = float(default_ms)
    clamped = min(max(number, float(low_ms)), float(high_ms))
    return clamped / 1000.0


def num_speakers_or_none(value: Any) -> Optional[int]:
    """-1 (auto) or a known speaker count 1..64, else None."""
    if isinstance(value, bool) or not isinstance(value, int):
        return None
    if value == -1 or 1 <= value <= MAX_KNOWN_SPEAKERS:
        return value
    return None
