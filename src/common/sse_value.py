"""SSE screen-frame shape judgement sole authority (sse-check).

The desktop/browser screen SSE faces took tampered service frames
straight through: a non-dict first frame crashed 500,
``available="false"`` streamed a fake frame, container
media_type/sha256/reason stringified (secret fields included) into
the stream and the 409 body, non-bytes data killed the stream
mid-flight, a 20MiB frame streamed unbounded, a forged sha256 was
echoed as truth, and mid-stream exception text rode the
unavailable frame. Garbage now fails closed: only a plain dict
frame with literal ``available is True``, an allowlisted image
media type and bounded real bytes streams; sha256 is always
recomputed from the bytes; reasons are bounded single-line text
with no secret shape, else the neutral default; exception reasons
keep the type name only.
"""
from __future__ import annotations

import hashlib
from typing import Any, Optional, Tuple

from src.common.failure_value import failure_text_or_empty
from src.common.redaction import contains_secret

__all__ = [
    "MAX_FRAME_BYTES",
    "frame_parts_or_none",
    "frame_reason_or_default",
    "screenshot_bytes_or_none",
]

MAX_FRAME_BYTES = 16 * 1024 * 1024
_MEDIA_TYPES = frozenset({
    "image/png", "image/jpeg", "image/bmp", "image/gif",
    "image/webp",
})
_MAX_REASON_CHARS = 500


def screenshot_bytes_or_none(value: Any) -> Optional[bytes]:
    """Bounded real image bytes only; garbage reads None."""
    if type(value) is bytearray:
        value = bytes(value)
    if type(value) is not bytes or not value:
        return None
    if len(value) > MAX_FRAME_BYTES:
        return None
    return value


def frame_parts_or_none(
        frame: Any) -> Optional[Tuple[str, bytes, str]]:
    """(media_type, data, true sha256) for a real frame, else None."""
    if type(frame) is not dict or frame.get("available") is not True:
        return None
    media = frame.get("media_type")
    if type(media) is not str or media not in _MEDIA_TYPES:
        return None
    data = screenshot_bytes_or_none(frame.get("data"))
    if data is None:
        return None
    return media, data, hashlib.sha256(data).hexdigest()


def frame_reason_or_default(frame: Any, default: str) -> str:
    """Bounded secret-free reason text, else the neutral default."""
    if type(frame) is not dict:
        return default
    text = failure_text_or_empty(frame.get("reason"),
                                 _MAX_REASON_CHARS)
    if not text or contains_secret(text):
        return default
    return text
