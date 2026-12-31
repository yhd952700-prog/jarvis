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

checksum-check-c: evil str subclasses answered strip() twice
(valid first, secret second) and the secret rode as the judged
digest; etag ``W/``/``""``/``W/abc``/``a"b``/``*``/secret/PUA
rode as validators. Exact str only, ASCII padding only, etag
shape exact, secret-shaped etags refused (distill authority).
"""
from __future__ import annotations

import base64
import binascii
import re
import unicodedata
from typing import Any, Optional

from .base64_codec import b64_decode
from src.common.policy_value import UNSAFE_UNASSIGNED_PRIVATE_CATEGORIES

__all__ = [
    "etag_matches", "judged_content_md5", "judged_etag",
    "judged_md5_hex", "judged_sha1_hex",
]

_MD5_RE = re.compile(r"[0-9a-fA-F]{32}")
_SHA1_RE = re.compile(r"[0-9a-fA-F]{40}")
_ASCII_WS = " \t\r\n"
_BAD_CATEGORIES = UNSAFE_UNASSIGNED_PRIVATE_CATEGORIES


def _exact_stripped(value: Any) -> Optional[str]:
    if type(value) is not str or len(value) > 512:
        return None
    return value.strip(_ASCII_WS)


def judged_md5_hex(value: Any) -> Optional[str]:
    """Real 32-hex MD5 text, normalised lowercase; else None."""
    text = _exact_stripped(value)
    if text is not None and _MD5_RE.fullmatch(text):
        return text.lower()
    return None


def judged_sha1_hex(value: Any) -> Optional[str]:
    """Real 40-hex SHA-1 text, normalised lowercase; else None."""
    text = _exact_stripped(value)
    if text is not None and _SHA1_RE.fullmatch(text):
        return text.lower()
    return None


def judged_content_md5(value: Any) -> Optional[str]:
    """Canonical base64 Content-MD5 (16 raw bytes); else None.

    A 32-hex MD5 is the same digest in the other spelling and is
    normalised to base64; garbage never rides into the header.
    """
    text = _exact_stripped(value)
    if text is None:
        return None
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
    """Bounded ETag token/quoted/weak text, no controls; else None.

    Weak prefix only before a quoted tag (lowercase ``w/`` is the
    same validator, normalised); empty quotes, bare ``W/``, a
    quote inside a token, ``*`` (a request wildcard, never a
    stored validator), secret-shaped and invisible text refuse.
    """
    text = _exact_stripped(value)
    if not text or len(text) > 128 or text == "*":
        return None
    if any(ch.isspace() or ch == "\ufffd"
           or unicodedata.category(ch) in _BAD_CATEGORIES
           for ch in text):
        return None
    from .distill_value import secret_shaped
    if secret_shaped(text):
        return None
    weak = text[:2] in ("W/", "w/")
    core = text[2:] if weak else text
    if weak and not (len(core) >= 3 and core.startswith('"')
                     and core.endswith('"')):
        return None
    if '"' in core:
        if len(core) < 3 or not (core.startswith('"')
                                 and core.endswith('"')) \
                or '"' in core[1:-1]:
            return None
    return ("W/" + core) if weak else text


def etag_matches(header: Any, etag: Any) -> bool:
    """If-None-Match weak comparison against one judged etag.

    ``*`` matches only as the sole value; a weak prefix must sit
    directly on its quoted tag (``W/ "abc"`` never matched a
    resource it did not name). Garbage shapes read no-match.
    """
    judged = judged_etag(etag)
    text = _exact_stripped(header)
    if judged is None or text is None or not text or len(text) > 4096:
        return False
    if text == "*":
        return True
    core = judged[2:] if judged.startswith("W/") else judged
    for part in text.split(","):
        candidate = judged_etag(part.strip(_ASCII_WS))
        if candidate is None:
            continue
        cand_core = candidate[2:] if candidate.startswith("W/") \
            else candidate
        if cand_core == core:
            return True
    return False
