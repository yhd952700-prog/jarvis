"""File-type sniffing single exit.

Backed by filetype (MIT), which matches magic bytes against 79
known formats -- used directly as a library, no magic tables
reimplemented here.  Extension-based guessing stays with the
caller: this module only inspects content bytes.  Fail-closed:
non-bytes input, empty/oversized input, or content matching no
known format returns ``None`` instead of a guessed type.
"""

from __future__ import annotations

import filetype

_MAX_BYTES = 1024 * 1024
_HEAD_BYTES = 8192


def sniff_file_type(data: object) -> dict | None:
    """Sniff extension/mime from content bytes, or ``None``."""
    if not isinstance(data, (bytes, bytearray)):
        return None
    if not 1 <= len(data) <= _MAX_BYTES:
        return None
    try:
        kind = filetype.guess(bytes(data[:_HEAD_BYTES]))
    except Exception:
        return None
    if kind is None:
        return None
    extension = getattr(kind, "extension", None)
    mime = getattr(kind, "mime", None)
    if not isinstance(extension, str) or not extension:
        return None
    if not isinstance(mime, str) or not mime:
        return None
    return {"extension": extension, "mime": mime}
