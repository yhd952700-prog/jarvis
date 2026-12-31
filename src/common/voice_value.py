"""Human-voice judgement boundary validation (dual340 A).

Single authority for the remaining voice numbers that are
not already judged elsewhere: voiceprint similarity and
threshold sit behind ``ratio_value``/``cosine``, voice
settings and VAD/STT segment judgements sit behind their
TS cores, and TTS voice-name selection sits behind
``timbre_value``. What was left judged raw numbers:
session latency budgets, cloud TTS spend ledger reads,
TTS char count, and turn timing diagnostics.

Numeric verdicts live in the TS core ``voice.value``
(sidecar/src/voice-value-judgement.ts); this module keeps
probes only (kind + float repr; no ledger or env text
crosses IPC). Core unavailable reads fail safe: budget
default, transcribe base budget, spend/chars zero,
timing absent. Former Python verdicts deleted.
"""
from __future__ import annotations

import math
import re
from typing import Any, Optional

#: Latency budget ceiling: ten minutes. A voice turn
#: budget above this is a misconfiguration, not a budget.
MAX_BUDGET_MS = 600_000
#: Timing diagnostic ceiling: one hour in milliseconds.
MAX_TIMING_MS = 3_600_000.0
#: Char-count ceiling for one TTS estimate.
MAX_CHARS = 10_000_000


def _judge(method: str, params: dict):
    from src.dual_engine.voice_value_judgement import judge

    try:
        verdict = judge(method, "global_legacy", params)
    except Exception:
        return None
    return verdict if type(verdict) is dict else None


_NUM_TEXT = re.compile(
    r"[+-]?(?:\d+\.?\d*|\.\d+)(?:[eE][+-]?\d+)?\Z")


def _fact(value: Any) -> dict:
    """Probe: kind + float repr; verdict in TS.

    Exact types only (voice-check-e): evil str strip /
    evil float __float__ fabricated facts, a huge digit
    string materialised whole in float(), and a huge int
    overflowed. Digit strings keep the env contract kind;
    other numeric strings keep the old float() ledger
    kind; everything else numeric is a plain value.
    """
    if value is None:
        return {"kind": "none", "value": None}
    if type(value) is bool:
        return {"kind": "bool_true" if value else "bool_false",
                "value": None}
    if type(value) is str:
        if len(value) > 64:
            return {"kind": "invalid", "value": None}
        text = value.strip()
        if not _NUM_TEXT.match(text):
            return {"kind": "str", "value": None}
        number = float(text)
        kind = "digit_str" if text.isdigit() else "str_num"
        return {"kind": kind, "value": repr(number)}
    if type(value) is int:
        if abs(value) > 10 ** 15:
            return {"kind": "invalid", "value": None}
        return {"kind": "value", "value": repr(float(value))}
    if type(value) is float:
        return {"kind": "value", "value": repr(value)}
    return {"kind": "invalid", "value": None}


def _verdict_number(method: str, params: dict,
                    low: float, high: float,
                    integer: bool = False) -> Optional[float]:
    """Tampered verdicts never refill past the TS ranges
    (voice-check-e): inf crashed int(), negative spend /
    chars / timing rode out, huge budgets widened."""
    verdict = _judge(method, params)
    raw = verdict.get("value") if verdict else None
    if type(raw) is not str or len(raw) > 64 \
            or not _NUM_TEXT.match(raw):
        return None
    number = float(raw)
    if not math.isfinite(number) or not low <= number <= high:
        return None
    if integer and number != int(number):
        return None
    return number


def _judged_default(default: Any) -> int:
    if type(default) is int and 1 <= default <= MAX_BUDGET_MS:
        return default
    return 2000


def budget_ms_or_default(value: Any, default: int) -> int:
    """Latency budget ms: strict positive int within the
    ceiling (digit strings accepted, the env contract),
    else the shipped default."""
    judged = _judged_default(default)
    out = _verdict_number("budget", {
        "value": _fact(value), "default": _fact(judged)},
        1, MAX_BUDGET_MS, integer=True)
    return judged if out is None else int(out)


def transcribe_budget_ms_value(
        audio_seconds: Any, env_raw: Any) -> int:
    """Transcribe budget: env override within the ceiling,
    else 2000ms + 250ms per audio second. Unusable audio
    length reads as zero seconds (base budget), never a
    crash and never an unbounded budget."""
    if type(env_raw) is str and env_raw.strip():
        env = _fact(env_raw)
    else:
        env = {"kind": "absent", "value": None}
    out = _verdict_number("transcribe", {
        "audio": _fact(audio_seconds), "env": env},
        1, MAX_BUDGET_MS, integer=True)
    return 2000 if out is None else int(out)


def spend_usd_or_zero(value: Any) -> float:
    """Stored TTS spend: finite non-negative amount
    (numeric strings keep the old ledger contract),
    else zero -- junk never crashes the status read and
    negative/NaN spend never widens or poisons the cap."""
    out = _verdict_number("spend", {"value": _fact(value)}, 0, 10 ** 15)
    return 0.0 if out is None else out


def char_count_or_zero(value: Any) -> int:
    """TTS char count: finite non-negative, truncated as
    before, capped; junk reads as zero chars."""
    out = _verdict_number("chars", {"value": _fact(value)}, 0, MAX_CHARS, integer=True)
    return 0 if out is None else int(out)


def timing_ms_or_none(value: Any) -> Optional[float]:
    """Turn timing diagnostic: finite non-negative ms
    within an hour, else absent (None)."""
    return _verdict_number("timing", {"value": _fact(value)}, 0, MAX_TIMING_MS)


#: Barge-in floors mirror Pipecat's shipped VAD defaults
#: (confidence 0.7, start_secs 0.2): below either, sound
#: over the agent is noise, not a user taking the turn.
BARGE_MIN_CONFIDENCE = 0.7
BARGE_MIN_SPEECH_MS = 200
#: A single word shorter than this over the agent is a
#: backchannel acknowledgement, not an interruption.
BACKCHANNEL_MAX_MS = 600
MAX_BARGE_SPEECH_MS = 60_000
MAX_BARGE_WORDS = 10_000


def judged_barge_in(confidence: Any, speech_ms: Any,
                    word_count: Any,
                    agent_speaking: Any) -> Optional[str]:
    """Barge-in verdict (Pipecat audit 2026-12-29).

    Sole authority for whether sound over the agent's
    speech stops TTS: ``interrupt`` only for confident,
    sustained, real words while the agent is speaking;
    a short single word reads ``backchannel`` (keep
    talking); low-confidence, too-brief, wordless, or
    agent-silent sound reads ``ignore``. Garbage reads
    None and never stops speech -- a cough, a shadow
    bool, or a NaN confidence must not cut the agent
    off, and an acknowledgement must not either.
    """
    if type(confidence) not in (int, float) \
            or type(speech_ms) is not int \
            or type(word_count) is not int \
            or type(agent_speaking) is not bool:
        return None
    if not math.isfinite(confidence) \
            or not 0 <= confidence <= 1 \
            or not 0 <= speech_ms <= MAX_BARGE_SPEECH_MS \
            or not 0 <= word_count <= MAX_BARGE_WORDS:
        return None
    if not agent_speaking or word_count == 0 \
            or confidence < BARGE_MIN_CONFIDENCE \
            or speech_ms < BARGE_MIN_SPEECH_MS:
        return "ignore"
    if word_count == 1 and speech_ms < BACKCHANNEL_MAX_MS:
        return "backchannel"
    return "interrupt"


def barge_in_may_stop_tts(confidence: Any, speech_ms: Any,
                          word_count: Any,
                          agent_speaking: Any) -> bool:
    """Only an exact interrupt verdict stops TTS."""
    return judged_barge_in(
        confidence, speech_ms, word_count,
        agent_speaking) == "interrupt"


#: Turn-end floors (LiveKit Agents audit 2026-12-29):
#: semantic turn detection ends a turn only after a
#: minimum silence, and a max-wait cap stops a low
#: semantic score hanging the conversation forever.
TURN_MIN_SILENCE_MS = 500
TURN_SEMANTIC_FLOOR = 0.7
TURN_MAX_WAIT_MS = 6_000
#: Silence-only fallback when no semantic model runs:
#: the LiveKit turn models are framework-restricted
#: (MODEL_LICENSE), so no verdict may require them.
TURN_SILENCE_ONLY_MS = 1_500
MAX_TURN_SILENCE_MS = 60_000


def judged_turn_end(silence_ms: Any,
                    semantic_prob: Any,
                    transcript_final: Any,
                    user_speaking: Any) -> Optional[str]:
    """Turn-end verdict (LiveKit Agents audit).

    Sole authority for whether the user has finished
    their turn: ``respond`` only after the silence
    floor with a final transcript and either a
    semantic score at/above the floor, the max-wait
    cap, or (no semantic model at all) the longer
    silence-only floor. Still speaking, a partial
    transcript, too little silence, or mid-thought
    semantics read ``wait``. Garbage reads None and
    never responds -- a shadow bool, a string score,
    or NaN must not cut the user off mid-sentence.
    """
    if type(silence_ms) is not int \
            or type(transcript_final) is not bool \
            or type(user_speaking) is not bool:
        return None
    if semantic_prob is not None and (
            type(semantic_prob) not in (int, float)
            or not math.isfinite(semantic_prob)
            or not 0 <= semantic_prob <= 1):
        return None
    if not 0 <= silence_ms <= MAX_TURN_SILENCE_MS:
        return None
    if user_speaking or not transcript_final \
            or silence_ms < TURN_MIN_SILENCE_MS:
        return "wait"
    if silence_ms >= TURN_MAX_WAIT_MS:
        return "respond"
    if semantic_prob is None:
        return "respond" if silence_ms >= TURN_SILENCE_ONLY_MS \
            else "wait"
    return "respond" if semantic_prob >= TURN_SEMANTIC_FLOOR \
        else "wait"


def turn_may_respond(silence_ms: Any,
                     semantic_prob: Any,
                     transcript_final: Any,
                     user_speaking: Any) -> bool:
    """Only an exact respond verdict ends the turn."""
    return judged_turn_end(
        silence_ms, semantic_prob,
        transcript_final, user_speaking) == "respond"
#: ASR model runtime memory (MB), whisper.cpp README
#: table (tiny 273 / base 388 / small 852 / medium
#: 2.1 GB / large 3.9 GB); large-v3-turbo ~2.2 GB.
#: English-only (.en) weights share their tier memory.


ASR_MODEL_RAM_MB = {
    "tiny": 273, "tiny.en": 273,
    "base": 388, "base.en": 388,
    "small": 852, "small.en": 852,
    "medium": 2100, "medium.en": 2100,
    "large-v1": 3900, "large-v2": 3900,
    "large-v3": 3900, "large-v3-turbo": 2200,
}
MAX_ASR_RAM_MB = 1_048_576
_ASR_LANGUAGE_RE = re.compile(r"[a-z]{2,3}\Z")


def judged_asr_model(model: Any, language: Any,
                     available_ram_mb: Any) -> Optional[str]:
    """ASR model fit verdict (whisper.cpp audit
    2026-12-29).

    Sole authority for whether a local transcription
    model may load: ``fit`` only when the exact model
    tier's runtime memory fits the machine and the
    weights cover the language. English-only (.en)
    weights asked for another language read
    ``language_mismatch`` -- they would transcribe
    Chinese as confident English nonsense. A tier
    bigger than the machine reads ``too_large`` --
    loading large-v3 on a 1 GB box is an OOM kill,
    not a quality upgrade. Garbage model, language,
    or memory reads None and never loads; no tier is
    ever silently substituted.
    """
    if type(model) is not str \
            or model not in ASR_MODEL_RAM_MB \
            or type(language) is not str \
            or not _ASR_LANGUAGE_RE.match(language) \
            or type(available_ram_mb) is not int \
            or not 1 <= available_ram_mb <= MAX_ASR_RAM_MB:
        return None
    if model.endswith(".en") and language != "en":
        return "language_mismatch"
    if ASR_MODEL_RAM_MB[model] > available_ram_mb:
        return "too_large"
    return "fit"


def asr_model_may_load(model: Any, language: Any,
                       available_ram_mb: Any) -> bool:
    """Only an exact fit verdict may load the model."""
    return judged_asr_model(
        model, language, available_ram_mb) == "fit"


#: Wake-gated streaming (XiaoZhi ESP32 audit 2026-12-29):
#: offline wake word on device, audio streams only after
#: an exact wake inside a bounded session window; full
#: duplex only on AEC-capable hardware.
WAKE_SESSION_WINDOW_MS = 120_000


def judged_wake_stream(wake_detected: Any,
                       since_wake_ms: Any,
                       aec_capable: Any) -> Optional[str]:
    """Wake-stream verdict (XiaoZhi ESP32 audit).

    Sole authority for opening a hardware voice stream:
    no exact wake or an expired session window reads
    ``closed`` (microphone audio never leaves the device
    on a guess); a fresh wake reads ``full_duplex`` only
    with AEC, else ``half_duplex``. Garbage (shadow
    bool/string/negative) reads None and never opens.
    """
    if type(wake_detected) is not bool \
            or type(aec_capable) is not bool \
            or type(since_wake_ms) is not int \
            or since_wake_ms < 0:
        return None
    if not wake_detected \
            or since_wake_ms > WAKE_SESSION_WINDOW_MS:
        return "closed"
    return "full_duplex" if aec_capable else "half_duplex"


def wake_stream_may_open(wake_detected: Any,
                         since_wake_ms: Any,
                         aec_capable: Any) -> bool:
    """Only an exact open verdict streams audio."""
    return judged_wake_stream(
        wake_detected, since_wake_ms, aec_capable) in (
            "full_duplex", "half_duplex")


def judged_wake_word(score: Any, threshold: Any,
                     phrase_exact: Any, vad_speech: Any,
                     owner_opt_in: Any) -> Optional[str]:
    """Wake-word verdict (sherpa-onnx audit 2026-12-29).

    Sole authority for whether keyword spotting opens
    listening: ``wake`` only for an exact enrolled
    phrase, scored at or over its per-keyword
    threshold, over VAD-confirmed speech, with the
    owner's exact opt-in to always-on spotting.
    No opt-in reads ``refuse_disabled`` -- always-on
    listening is never a default. A near-miss phrase,
    a below-threshold score, or non-speech reads
    ``ignore``. Garbage (shadow bool, NaN, a zero
    threshold that would wake on anything) reads
    None and never wakes.
    """
    if type(score) not in (int, float) \
            or type(threshold) not in (int, float) \
            or type(phrase_exact) is not bool \
            or type(vad_speech) is not bool \
            or type(owner_opt_in) is not bool:
        return None
    if not math.isfinite(score) \
            or not math.isfinite(threshold) \
            or not 0 <= score <= 1 \
            or not 0 < threshold <= 1:
        return None
    if not owner_opt_in:
        return "refuse_disabled"
    if not phrase_exact or not vad_speech \
            or score < threshold:
        return "ignore"
    return "wake"


def wake_word_may_listen(score: Any, threshold: Any,
                         phrase_exact: Any,
                         vad_speech: Any,
                         owner_opt_in: Any) -> bool:
    """Only an exact wake verdict opens listening."""
    return judged_wake_word(
        score, threshold, phrase_exact, vad_speech,
        owner_opt_in) == "wake"


#: Hotword boost (FunASR audit 2026-12-29): contextual
#: ASR boosts domain words by weight; bounded weight
#: recognises names, excessive weight manufactures
#: substitutions everywhere.
MAX_HOTWORD_WEIGHT = 50
MAX_HOTWORD_CHARS = 32


def judged_hotword_boost(word: Any,
                         weight: Any) -> Optional[str]:
    """Hotword-boost verdict (FunASR audit).

    Sole authority for applying an ASR hotword: an exact
    bounded word (no whitespace or control characters)
    with weight 1..50 reads ``apply``; weight 0 reads
    ``no_boost``; above the cap reads
    ``refuse_overboost`` -- an over-boosted hotword is
    heard in audio that never said it. Garbage word or
    weight (shadow bool/string/float/negative) reads
    None and never applies.
    """
    if type(word) is not str \
            or not 1 <= len(word) <= MAX_HOTWORD_CHARS \
            or any(ch.isspace() or ord(ch) < 32
                   for ch in word) \
            or type(weight) is not int or weight < 0:
        return None
    if weight == 0:
        return "no_boost"
    if weight > MAX_HOTWORD_WEIGHT:
        return "refuse_overboost"
    return "apply"


def hotword_may_apply(word: Any, weight: Any) -> bool:
    """Only an exact apply verdict boosts the hotword."""
    return judged_hotword_boost(word, weight) == "apply"
