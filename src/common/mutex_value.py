"""Mutex shape judging — sole authority for mutex keys/stems/lock objects.

A mutex keyed by garbage either crashes (unhashable), silently shares one
lock across principals (empty/None/bool==1), or splits one identity into
two locks (whitespace spellings) — all exclusion failures. Judged here,
delegating text/root shapes to lock_value.
"""
from __future__ import annotations

import hashlib
import re
import threading
from typing import Any, Optional

from .lock_value import lock_root_or_none

__all__ = [
    "mutex_key_or_none", "mutex_stem_or_none", "mutex_name_stem",
    "mutex_root_or_none", "is_real_lock", "clean_key_part",
]

_STEM = re.compile(r"^[A-Za-z0-9_][A-Za-z0-9._-]{0,127}$")
_LOCK_TYPES = (type(threading.Lock()), type(threading.RLock()))


def mutex_key_or_none(value: Any) -> Optional[str]:
    """Keyed-lock identity: non-empty single-line text, stripped spelling.

    Overlong keys are rejected, never truncated: truncation made two
    distinct long ids sharing a 256-char prefix collide on one lock.
    """
    if type(value) is not str or "\x00" in value or len(value) > 4096:
        return None
    judged = " ".join(value.split())
    if not judged or len(judged) > 256:
        return None
    return judged


def mutex_stem_or_none(value: Any) -> Optional[str]:
    if type(value) is not str or not _STEM.match(value):
        return None
    if ".." in value or value.endswith("."):
        return None
    if value.split(".")[0].upper() in _WINDOWS_RESERVED:
        return None
    return value


def mutex_name_stem(name: Any) -> Optional[str]:
    """Lease name -> filename stem; digest always survives truncation."""
    if type(name) is not str or len(name) > 4096 or not name.strip():
        return None
    try:
        digest = hashlib.sha1(
            name.encode("utf-8"), usedforsecurity=False).hexdigest()[:10]
    except UnicodeEncodeError:
        return None
    out = "".join(ch if (ch.isalnum() or ch in "-_.") else "_" for ch in name)
    out = out.strip(" .") or "default"
    stem = f"{out[:100]}-{digest}"
    if stem.split("-")[0].upper() in _WINDOWS_RESERVED:
        stem = f"_{stem}"
    return stem


_WINDOWS_RESERVED = frozenset(
    ["CON", "PRN", "AUX", "NUL"]
    + [f"COM{i}" for i in range(1, 10)]
    + [f"LPT{i}" for i in range(1, 10)])


def mutex_root_or_none(value: Any):
    return lock_root_or_none(value)


def is_real_lock(value: Any) -> bool:
    return type(value) in _LOCK_TYPES


def clean_key_part(value: Any) -> Optional[str]:
    """Composite-key part: text only, separator NUL never rides in."""
    if type(value) is not str or len(value) > 1024:
        return None
    return value.replace("\x00", "")
