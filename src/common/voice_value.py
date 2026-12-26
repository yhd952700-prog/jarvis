"""Human-voice judgement boundary validation.

Single authority for the remaining voice numbers that are
not already judged elsewhere: voiceprint similarity and
threshold sit behind ``ratio_value``/``cosine``, voice
settings and VAD/STT segment judgements sit behind their
TS cores, and TTS voice-name selection sits behind
``timbre_value``. What was left judged raw numbers:

* session latency budgets -- env digits were unbounded
  (a huge budget is no budget) and the transcribe budget
  crashed on Inf audio seconds;
* cloud TTS spend ledger reads -- ``float()`` crashed on
  junk entries, NaN spend poisoned every later budget
  verdict, negative spend widened the cap;
* TTS char count -- ``int()`` crashed on NaN/Inf;
* turn timing diagnostics -- NaN/Inf/negative/huge
  timings were stored and returned as invalid values.

Fail-closed readings: an unusable budget reads as the
shipped default, unusable spend/chars read as zero
(never negative, so a corrupt ledger cannot widen a
cap), an unusable timing reads as absent.
"""
from __future__ import annotations

import math
from typing import Any, Optional

#: Latency budget ceiling: ten minutes. A voice turn
#: budget above this is a misconfiguration, not a budget.
MAX_BUDGET_MS = 600_000
#: Timing diagnostic ceiling: one hour in milliseconds.
MAX_TIMING_MS = 3_600_000.0
#: Char-count ceiling for one TTS estimate.
MAX_CHARS = 10_000_000


def _finite_number(value: Any) -> Optional[float]:
    if isinstance(value, bool) or value is None:
        return None
    try:
        number = float(value)
    except (TypeError, ValueError, OverflowError):
        return None
    return number if math.isfinite(number) else None


def budget_ms_or_default(value: Any, default: int) -> int:
    """Latency budget ms: strict positive int within the
    ceiling (digit strings accepted, the env contract),
    else the shipped default."""
    if isinstance(value, str):
        text = value.strip()
        if not text.isdigit():
            return default
        value = int(text)
    number = _finite_number(value)
    if number is None or number != int(number):
        return default
    budget = int(number)
    return budget if 1 <= budget <= MAX_BUDGET_MS else default


def transcribe_budget_ms_value(
        audio_seconds: Any, env_raw: Any) -> int:
    """Transcribe budget: env override within the ceiling,
    else 2000ms + 250ms per audio second. Unusable audio
    length reads as zero seconds (base budget), never a
    crash and never an unbounded budget."""
    if isinstance(env_raw, str) and env_raw.strip():
        budget = budget_ms_or_default(env_raw, 0)
        if budget:
            return budget
    seconds = _finite_number(audio_seconds)
    if seconds is None or seconds < 0:
        seconds = 0.0
    return min(MAX_BUDGET_MS, int(2000 + 250 * seconds))


def spend_usd_or_zero(value: Any) -> float:
    """Stored TTS spend: finite non-negative amount
    (numeric strings keep the old ledger contract),
    else zero -- junk never crashes the status read and
    negative/NaN spend never widens or poisons the cap."""
    number = _finite_number(value)
    if number is None or number < 0:
        return 0.0
    return round(number, 6)


def char_count_or_zero(value: Any) -> int:
    """TTS char count: finite non-negative, truncated as
    before, capped; junk reads as zero chars."""
    number = _finite_number(value)
    if number is None or number < 0:
        return 0
    return min(MAX_CHARS, int(number))


def timing_ms_or_none(value: Any) -> Optional[float]:
    """Turn timing diagnostic: finite non-negative ms
    within an hour, else absent (None)."""
    number = _finite_number(value)
    if number is None or number < 0 or number > MAX_TIMING_MS:
        return None
    return number
