"""Checksum shape judgement sole authority (checksum-check 20261227).

Residual checksum surfaces after hash-check (sha256 gates):
Medium image md5 / Box sha1+etag+Content-MD5 / CLI backup record
checksum / console If-None-Match / bundle member checksums.
Garbage checksums rode into records, headers and return dicts
(container md5, CRLF etag, non-base64 Content-MD5, tuple member
keys), and garbage shapes crashed gates (list If-None-Match,
str member content). A checksum is judged here once: real digest
text normalised, anything else None; callers fail closed.
sha256 judgement stays in hash_value, delegated not duplicated.
"""
from __future__ import annotations

import base64
import binascii
import re
import unicodedata
from typing import Any, Optional

from .base64_codec import b64_decode

__all__ = [
    "judged_content_md5", "judged_etag", "judged_md5_hex",
    "judged_sha1_hex",
]

_MD5_RE = re.compile(r"[0-9a-fA-F]{32}")
_SHA1_RE = re.compile(r"[0-9a-fA-F]{40}")


def judged_md5_hex(value: Any) -> Optional[str]:
    """Real 32-hex MD5 text, normalised lowercase; else None."""
    if isinstance(value, str) and _MD5_RE.fullmatch(value.strip()):
        return value.strip().lower()
    return None


def judged_sha1_hex(value: Any) -> Optional[str]:
    """Real 40-hex SHA-1 text, normalised lowercase; else None."""
    if isinstance(value, str) and _SHA1_RE.fullmatch(value.strip()):
        return value.strip().lower()
    return None


def judged_content_md5(value: Any) -> Optional[str]:
    """Canonical base64 Content-MD5 (16 raw bytes); else None.

    A 32-hex MD5 is the same digest in the other spelling and is
    normalised to base64; garbage never rides into the header.
    """
    if not isinstance(value, str):
        return None
    text = value.strip()
    hex_md5 = judged_md5_hex(text)
    if hex_md5 is not None:
        return base64.b64encode(bytes.fromhex(hex_md5)).decode("ascii")
    try:
        raw = b64_decode(text)
    except (binascii.Error, ValueError):
        return None
    if len(raw) != 16:
        return None
    canonical = base64.b64encode(raw).decode("ascii")
    return canonical if canonical == text else None


def judged_etag(value: Any) -> Optional[str]:
    """Bounded ETag token/quoted/weak text, no controls; else None."""
    if not isinstance(value, str):
        return None
    text = value.strip()
    if not text or len(text) > 128:
        return None
    if any(ch.isspace() or unicodedata.category(ch) in ("Cc", "Cs", "Cf")
           for ch in text):
        return None
    core = text[2:] if text.startswith("W/") else text
    if core.startswith('"') or core.endswith('"'):
        if len(core) < 2 or not (core.startswith('"')
                                 and core.endswith('"')):
            return None
        if '"' in core[1:-1]:
            return None
    return text
