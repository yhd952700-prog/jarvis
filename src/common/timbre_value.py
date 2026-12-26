"""Timbre boundary validation (timbre-sweep 2026-12-26).

Single authority for "which voice/instrument timbre" at
product boundaries. The cloud TTS fallback trusted the
configured voice blindly, so a blank or junk
``JARVIS_VOICE_TTS_VOICE`` was sent to the cloud API as-is
and a non-string requested voice crashed on ``.strip()``;
the local provider treated a whitespace-only voice as a
real voice name instead of the default. Here a requested
known cloud voice wins, then a known configured voice,
then the shipped default -- junk never reaches the API.
Bool, numbers (even NaN/Inf), None and junk refuse to the
default instead of guessing. The MIDI program byte
(instrument/timbre selection) is a strict int in 0..127.
"""
from __future__ import annotations

from typing import Any, Optional

#: OpenAI speech known voices; a local Kokoro voice name
#: (e.g. zm_010) sent to the cloud is only rejected there,
#: so anything off this table falls back, never forwards.
CLOUD_TTS_VOICES = frozenset({
    "alloy", "ash", "ballad", "coral", "echo", "fable",
    "nova", "onyx", "sage", "shimmer", "verse",
})
DEFAULT_CLOUD_VOICE = "alloy"


def _clean_name(value: Any) -> str:
    if not isinstance(value, str):
        return ""
    return value.strip()


def cloud_voice_or_default(requested: Any,
                           configured: Any) -> str:
    """Known requested voice, else known configured voice,
    else the shipped default. Never blank, never junk."""
    name = _clean_name(requested)
    if name in CLOUD_TTS_VOICES:
        return name
    name = _clean_name(configured)
    if name in CLOUD_TTS_VOICES:
        return name
    return DEFAULT_CLOUD_VOICE


def voice_name_or_default(value: Any, default: str) -> str:
    """Trimmed voice name, or ``default`` for blank/junk.

    Unknown-but-well-formed names pass through: the local
    engine owns its voice table and rejects unknown names
    honestly there.
    """
    name = _clean_name(value)
    return name if name else default


def program_or_none(value: Any) -> Optional[int]:
    """MIDI program (instrument) number: strict int 0..127."""
    if isinstance(value, bool) or not isinstance(value, int):
        return None
    if type(value).__name__ in ("bool_", "bool8"):
        return None
    if value < 0 or value > 127:
        return None
    return value
