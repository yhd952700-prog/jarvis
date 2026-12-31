"""Timbre boundary validation.

Single authority for "which voice/instrument
timbre" at product boundaries is the TS core
``timbre.value``
(sidecar/src/timbre-value-judgement.ts,
dual-engine 333 batch A): a requested known
cloud TTS voice wins, then a known configured
voice, then the shipped default -- blank/junk
never reaches the cloud API; a local voice
name is present only when a non-blank string
was supplied (unknown-but-well-formed names
pass, the local engine owns its table and
rejects unknown names honestly there); the
MIDI program byte is a strict int in 0..127.
Bool, numbers (even NaN/Inf), None and junk
refuse to the default / ``None`` instead of
guessing.

This module keeps probes only (sha256 of the
stripped name for cloud voices, kind for local
names, strict-int string for program;
originals never cross). Core unavailable reads
fail closed: the shipped default voice for
cloud, the caller's default for local names,
``None`` for program -- never a guessed
timbre. Former Python judgement and voice
table deleted.
"""
from __future__ import annotations
from src.common.policy_value import NUMPY_BOOL_TYPE_NAMES

import hashlib
from typing import Any, Optional

#: Shipped cloud default; the known-voice table
#: itself lives in the TS core (hash form).
DEFAULT_CLOUD_VOICE = "alloy"


def _name_fact(value: Any):
    """Probe: kind + sha256 of stripped name."""
    if value is None:
        return {"kind": "none", "value": None}
    if type(value) is not str:
        return {"kind": "invalid", "value": None}
    name = value.strip()
    if not name:
        return {"kind": "blank", "value": None}
    digest = hashlib.sha256(
        name.encode("utf-8")).hexdigest()
    return {"kind": "name", "value": digest}


def _int_fact(value: Any):
    """Probe: kind + strict-int string."""
    if value is None:
        return {"kind": "none", "value": None}
    if isinstance(value, bool):
        return {"kind": "bool", "value": None}
    if type(value).__name__ in NUMPY_BOOL_TYPE_NAMES:
        return {"kind": "bool", "value": None}
    if isinstance(value, int):
        return {"kind": "value", "value": str(value)}
    return {"kind": "invalid", "value": None}


def _judge(method: str, params: dict) -> dict:
    from src.dual_engine.timbre_value_judgement import judge

    try:
        verdict = judge(method, "global_legacy", params)
    except Exception:
        return {}
    return verdict if isinstance(verdict, dict) else {}


def cloud_voice_or_default(requested: Any,
                           configured: Any) -> str:
    """Known requested voice, else known configured
    voice, else the shipped default. Never blank,
    never junk. Core unavailable also reads the
    shipped default, fail closed."""
    verdict = _judge("cloud_voice", {
        "requested": _name_fact(requested),
        "configured": _name_fact(configured),
    })
    voice = verdict.get("voice")
    if isinstance(voice, str) and voice.strip():
        return voice
    return DEFAULT_CLOUD_VOICE


def voice_name_or_default(value: Any, default: str) -> str:
    """Trimmed voice name, or ``default`` for
    blank/junk. Core unavailable also reads
    ``default``, fail closed."""
    verdict = _judge("voice_name", {
        "value": _name_fact(value),
    })
    if verdict.get("present") is True \
            and isinstance(value, str):
        return value.strip()
    return default


def program_or_none(value: Any) -> Optional[int]:
    """MIDI program (instrument) number: strict
    int 0..127, else ``None``."""
    verdict = _judge("program", {
        "value": _int_fact(value),
    })
    program = verdict.get("program")
    if isinstance(program, str):
        try:
            return int(program)
        except ValueError:
            return None
    return None
