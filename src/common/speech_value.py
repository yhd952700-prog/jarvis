"""Speech judgement authority (speech-sweep 2026-12-26;
dual339 A).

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

Numeric verdicts live in the TS core ``speech.value``
(sidecar/src/speech-value-judgement.ts); this module keeps
probes only (kind + float()/int repr; no transcript text,
audio or settings payload crosses IPC). Core unavailable
reads fail safe: bounds/speakers None, chunk/setting
shipped defaults. Former Python verdicts deleted.
"""
from __future__ import annotations

from typing import Any, Optional

#: Known-speaker cap for diarization; more speakers than this
#: use auto (-1). A huge count went straight to sherpa
#: num_clusters (unbounded clustering allocation).
MAX_KNOWN_SPEAKERS = 64

#: Recording chunk bounds (seconds); default is the shipped 0.1.
MIN_CHUNK_SECONDS = 0.01
MAX_CHUNK_SECONDS = 10.0
DEFAULT_CHUNK_SECONDS = 0.1


def _judge(method: str, params: dict):
    from src.dual_engine.speech_value_judgement import judge

    try:
        verdict = judge(method, "global_legacy", params)
    except Exception:
        return None
    return verdict if type(verdict) is dict else None


def _num_fact(value: Any) -> dict:
    """Probe: kind + float()/int repr string; verdict in TS."""
    if value is None:
        return {"kind": "none", "value": None}
    # Exact types only (speech-check-c): evil int __str__ put a
    # secret-shaped string into the IPC fact, evil float
    # __float__ fabricated the number, a huge int crashed str().
    if type(value) is bool:
        return {"kind": "bool_true" if value else "bool_false",
                "value": None}
    if type(value) is str:
        return {"kind": "str", "value": None}
    if type(value) is int:
        if abs(value) > 10**15:
            return {"kind": "invalid", "value": None}
        return {"kind": "int", "value": str(value)}
    if type(value) is not float:
        return {"kind": "invalid", "value": None}
    return {"kind": "value", "value": repr(value)}


def _verdict_number(method: str, params: dict) -> Optional[float]:
    verdict = _judge(method, params)
    raw = verdict.get("value") if verdict else None
    if type(raw) is not str or len(raw) > 64:
        return None
    try:
        out = float(raw)
    except ValueError:
        return None
    return out if out == out and abs(out) != float("inf") else None


def segment_bounds_or_none(start: Any, end: Any) -> Optional[tuple]:
    """Finite 0 <= start <= end segment bounds, else None.

    NaN bounds passed the old ``end < start`` gate (False for
    NaN) and landed in subtitles; negative/Inf bounds likewise.
    """
    verdict = _judge("segment", {
        "start": _num_fact(start), "end": _num_fact(end)})
    raw = verdict.get("value") if verdict else None
    if not (type(raw) is list and len(raw) == 2
            and all(type(item) is str and len(item) <= 64
                    for item in raw)):
        return None
    try:
        start, end = float(raw[0]), float(raw[1])
    except ValueError:
        return None
    if not (0 <= start <= end) or end == float("inf"):
        return None
    return start, end


def chunk_seconds_or_default(value: Any) -> float:
    """Recording chunk seconds in [0.01, 10], else the 0.1 default.

    NaN/Inf crashed int() in chunking; zero/negative made
    1-sample chunks (unbounded chunk list).
    """
    out = _verdict_number("chunk", {"value": _num_fact(value)})
    return DEFAULT_CHUNK_SECONDS if out is None else out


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
    out = _verdict_number("setting", {
        "value_ms": _num_fact(value_ms),
        "default_ms": _num_fact(default_ms),
        "low_ms": _num_fact(low_ms),
        "high_ms": _num_fact(high_ms),
    })
    if out is not None:
        return out
    if type(default_ms) not in (int, float) \
            or default_ms != default_ms \
            or abs(default_ms) == float("inf"):
        return 0.0
    return float(default_ms) / 1000.0


def num_speakers_or_none(value: Any) -> Optional[int]:
    """-1 (auto) or a known speaker count 1..64, else None."""
    out = _verdict_number("speakers", {"value": _num_fact(value)})
    return None if out is None else int(out)


# --- speech-check 2026-12-27: contract shape judgement ---
# Speech-family dual-engine adapters (speech value / stt / tts /
# voice translate / voice turns / voice value / vad) took
# tampered shapes straight through: a container space
# stringified (secret fields included) into the IPC envelope,
# an unhashable method crashed build_request, unknown methods
# echoed, bare params crashed, secret params rode, non-mapping
# responses/errors crashed unwrap_response while container
# error name/message rode repr, transport/sidecar exceptions
# echoed raw, garbage envelopes rode IPC, and a non-mapping
# sidecar outcome crashed. Judgement delegates to
# failure_value; garbage fails closed, nothing echoes.
# Briefing-speech (brief-check), voice shapes (voice-check-b)
# and audio/subtitle are not redone.


def judged_speech_space(value: Any) -> Optional[str]:
    """Bounded single-token envelope Space; garbage reads None."""
    from src.common.failure_value import failure_space_or_none
    return failure_space_or_none(value)


def judged_speech_method(value: Any, methods: Any) -> Optional[str]:
    from src.common.failure_value import failure_method_or_none
    return failure_method_or_none(value, methods)


def judged_speech_params(value: Any) -> Optional[dict]:
    """Real mapping params, secret-named keys dropped; else None."""
    from src.common.failure_value import failure_params_or_none
    return failure_params_or_none(value)


def speech_error_parts(error: Any, label: str) -> dict:
    """Judged error parts; neutral message carries the core label."""
    from src.common.failure_value import failure_error_parts
    parts = failure_error_parts(error)
    if parts["message"] == "model failure core refused":
        parts["message"] = f"{label} core refused"
    return parts
