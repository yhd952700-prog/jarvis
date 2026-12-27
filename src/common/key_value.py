"""Sole authority for integrity-key text/path/tag shape judging.

Garbage shapes fail closed and never echo the rejected value: a weak
or unbounded signing key, a container path, or a container integrity
tag must never be read as usable.
"""
from __future__ import annotations

import os
from pathlib import Path
from typing import Optional

_MIN_KEY = 16
_MAX_KEY = 512
_MAX_PATH = 4096
_MAX_TAG = 512


def judged_integrity_key(value) -> Optional[str]:
    """A usable registry signing key, or None.

    Generated keys are 64 hex chars; an operator-supplied key must be
    at least 16 chars, single-line, bounded. Weak keys never sign or
    verify (a 1-char HMAC key is brute-forceable offline).
    """
    if not isinstance(value, str):
        return None
    text = value.strip()
    if not (_MIN_KEY <= len(text) <= _MAX_KEY):
        return None
    if any(ord(ch) < 0x20 or ord(ch) == 0x7F for ch in text):
        return None
    return text


def judged_key_path(value) -> Optional[Path]:
    """A usable filesystem path, or None for container/evil shapes."""
    try:
        if isinstance(value, str):
            text = value
        elif isinstance(value, os.PathLike):
            text = os.fspath(value)
        else:
            return None
        if not isinstance(text, str) or not text.strip() \
                or len(text) > _MAX_PATH or "\x00" in text:
            return None
        return Path(text).expanduser()
    except Exception:  # noqa: BLE001 - evil __fspath__ is not a path
        return None


def integrity_tag_state(value) -> str:
    """``absent`` / ``tagged`` / ``invalid`` for a row integrity tag.

    Only a bounded single-line string counts as a tag. A container or
    number is tampering: it must neither be signed over (laundering)
    nor read as a valid tag.
    """
    if value is None:
        return "absent"
    if isinstance(value, str):
        text = value.strip()
        if not text:
            return "absent"
        if len(text) > _MAX_TAG or any(
                ord(ch) < 0x20 or ord(ch) == 0x7F for ch in text):
            return "invalid"
        return "tagged"
    return "invalid"
