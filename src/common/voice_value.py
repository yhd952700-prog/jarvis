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
    return verdict if isinstance(verdict, dict) else None


def _fact(value: Any) -> dict:
    """Probe: kind + float repr; verdict in TS.

    Digit strings keep the env contract kind; other
    numeric strings keep the old float() ledger contract
    kind; everything else numeric is a plain value.
    """
    if value is None:
        return {"kind": "none", "value": None}
    if isinstance(value, bool):
        return {"kind": "bool_true" if value else "bool_false",
                "value": None}
    if isinstance(value, str):
        text = value.strip()
        try:
            number = float(value)
        except (TypeError, ValueError, OverflowError):
            return {"kind": "str", "value": None}
        kind = "digit_str" if text.isdigit() else "str_num"
        return {"kind": kind, "value": repr(number)}
    try:
        return {"kind": "value", "value": repr(float(value))}
    except (TypeError, ValueError, OverflowError):
        return {"kind": "invalid", "value": None}


def _verdict_number(method: str, params: dict) -> Optional[float]:
    verdict = _judge(method, params)
    raw = verdict.get("value") if verdict else None
    if not isinstance(raw, str):
        return None
    try:
        return float(raw)
    except ValueError:
        return None


def budget_ms_or_default(value: Any, default: int) -> int:
    """Latency budget ms: strict positive int within the
    ceiling (digit strings accepted, the env contract),
    else the shipped default."""
    out = _verdict_number("budget", {
        "value": _fact(value), "default": _fact(default)})
    return default if out is None else int(out)


def transcribe_budget_ms_value(
        audio_seconds: Any, env_raw: Any) -> int:
    """Transcribe budget: env override within the ceiling,
    else 2000ms + 250ms per audio second. Unusable audio
    length reads as zero seconds (base budget), never a
    crash and never an unbounded budget."""
    if isinstance(env_raw, str) and env_raw.strip():
        env = _fact(env_raw)
    else:
        env = {"kind": "absent", "value": None}
    out = _verdict_number("transcribe", {
        "audio": _fact(audio_seconds), "env": env})
    return 2000 if out is None else int(out)


def spend_usd_or_zero(value: Any) -> float:
    """Stored TTS spend: finite non-negative amount
    (numeric strings keep the old ledger contract),
    else zero -- junk never crashes the status read and
    negative/NaN spend never widens or poisons the cap."""
    out = _verdict_number("spend", {"value": _fact(value)})
    return 0.0 if out is None else out


def char_count_or_zero(value: Any) -> int:
    """TTS char count: finite non-negative, truncated as
    before, capped; junk reads as zero chars."""
    out = _verdict_number("chars", {"value": _fact(value)})
    return 0 if out is None else int(out)


def timing_ms_or_none(value: Any) -> Optional[float]:
    """Turn timing diagnostic: finite non-negative ms
    within an hour, else absent (None)."""
    return _verdict_number("timing", {"value": _fact(value)})
