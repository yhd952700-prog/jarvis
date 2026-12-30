"""Base58 encode/decode single exit, backed by base58.

base58 (MIT) is the sole authority for Base58 (Bitcoin alphabet)
encoding in Jarvis; callers must not hand-roll alphabet math or
import base58 elsewhere. Base64 stays with
src/common/base64_codec.py -- different alphabet/padding, no dual
authority. Fail-closed: non-bytes/empty input, non-str/empty text,
characters outside the alphabet, whitespace, and bad checksums
return None, never raise. Size-capped both ways.
Daily entry (workbench) is still owed -- this exit alone is not a
user-facing completion.
"""
from __future__ import annotations

import base58

__all__ = [
    "base58_encode",
    "base58_decode",
    "base58_encode_check",
    "base58_decode_check",
]

_MAX_BYTES = 1_048_576
_MAX_TEXT = 1_500_000


def base58_encode(value: object) -> str | None:
    if not isinstance(value, (bytes, bytearray)) or not value:
        return None
    if len(value) > _MAX_BYTES:
        return None
    try:
        return base58.b58encode(bytes(value)).decode("ascii")
    except Exception:
        return None


def base58_decode(value: object) -> bytes | None:
    if not isinstance(value, str) or not value or len(value) > _MAX_TEXT:
        return None
    if any(ch.isspace() for ch in value):
        return None
    try:
        return base58.b58decode(value)
    except Exception:
        return None


def base58_encode_check(value: object) -> str | None:
    if not isinstance(value, (bytes, bytearray)) or not value:
        return None
    if len(value) > _MAX_BYTES:
        return None
    try:
        return base58.b58encode_check(bytes(value)).decode("ascii")
    except Exception:
        return None


def base58_decode_check(value: object) -> bytes | None:
    if not isinstance(value, str) or not value or len(value) > _MAX_TEXT:
        return None
    if any(ch.isspace() for ch in value):
        return None
    try:
        return base58.b58decode_check(value)
    except Exception:
        return None
