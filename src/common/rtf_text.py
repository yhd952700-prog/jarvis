"""RTF to plain text single exit, backed by striprtf (BSD-3-Clause).

striprtf is the sole authority for RTF text extraction in Jarvis;
callers must not import striprtf elsewhere and must not hand-parse
RTF. Fail-closed: non-str/bytes input, empty input, input that is
not an RTF document, or oversized input returns None, never raises.
Daily entry (docs convert / workbench) is still owed -- this exit
alone is not a user-facing completion.
"""
from __future__ import annotations

from striprtf.striprtf import rtf_to_text

__all__ = ["rtf_to_plain_text"]

_MAX_CHARS = 10_000_000


def rtf_to_plain_text(data: object) -> str | None:
    """Plain text from an RTF document (str or bytes), or None."""
    if isinstance(data, (bytes, bytearray, memoryview)):
        try:
            text = bytes(data).decode("utf-8", errors="strict")
        except UnicodeDecodeError:
            text = bytes(data).decode("latin-1")
    elif isinstance(data, str):
        text = data
    else:
        return None
    if not text or len(text) > _MAX_CHARS:
        return None
    if not text.lstrip().startswith("{\\rtf"):
        return None
    try:
        return rtf_to_text(text)
    except Exception:
        return None
