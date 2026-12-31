"""Prune/cleanup shape judgement sole authority (prune-check 2026-12-27).

Residual deletion surfaces trusted tampered shapes: a predictable
stamp temp name followed a planted symlink and overwrote its
target, duplicate stamp keys forged a fresh sweep, an evidence
sandbox's deep fresh file was invisible past the depth budget,
symlinked fingerprint/secret files impersonated the sandbox and
had ACLs tightened on their targets, allowlist version pruning
deleted foreign JSON (and followed a symlinked versions dir),
a negative goal-temp age deleted the only recovery copy, goal
recovery read symlinked/duplicate-key temp copies, and desktop
instance cleanup crashed on a garbage root and unlinked a
symlinked lock. Garbage now fails closed: deletion only ever
touches exact own shapes, reads are bounded/no-follow/strict,
and anything unjudgeable is kept. Strict JSON delegates to
atomic_value; this module owns only prune shapes.
"""
from __future__ import annotations

import math
import os
import re
import stat
from datetime import datetime
from pathlib import Path, PosixPath, WindowsPath
from typing import Any, Optional

from .atomic_value import strict_json_loads
from .policy_value import has_surrogate as _has_surrogate

__all__ = [
    "GOAL_TMP_MAX_BYTES",
    "STAMP_MAX_BYTES",
    "is_own_version_name",
    "is_regular_file_no_follow",
    "judged_older_than",
    "read_bounded_json_dict",
    "root_path_or_none",
]

#: Sweep stamp is three small fields; anything bigger is not ours.
STAMP_MAX_BYTES = 65536

#: Goal temp recovery copy cap: goals store is bounded by design
#: (active-goal cap), 16MiB is far above a legitimate copy.
GOAL_TMP_MAX_BYTES = 16 * 1024 * 1024

_MAX_OLDER_THAN = 10 * 365 * 24 * 3600.0

# Own allowlist version stamp: %Y%m%dT%H%M%S%f + ".json".
_VERSION_NAME = re.compile(r"^(\d{8}T\d{12})\.json\Z")


def judged_older_than(value: Any, default: float = 3600.0) -> float:
    """Exact finite non-negative age; garbage/negative reads default.

    A negative age puts the cutoff in the future and deletes fresh
    files (the only recovery copy); bool/str/container/NaN/inf are
    not ages. Default keeps the documented retention.
    """
    if type(value) is bool or type(value) not in (int, float):
        return default
    try:
        number = float(value)
    except (OverflowError, ValueError):
        return default
    if not math.isfinite(number) or number < 0:
        return default
    return min(number, _MAX_OLDER_THAN)


def is_regular_file_no_follow(path: Any) -> bool:
    """True only for a real regular file, never a symlink/dir/fifo."""
    if type(path) not in (str, PosixPath, WindowsPath):
        return False
    try:
        info = os.lstat(os.fspath(path))
    except (OSError, TypeError, ValueError):
        return False
    return stat.S_ISREG(info.st_mode)


def read_bounded_json_dict(path: Any, max_bytes: int) -> Optional[dict]:
    """Bounded no-follow strict-JSON dict read; garbage reads None.

    Symlinks, non-regular files, oversize, duplicate keys and
    NaN constants are all rejected without following or echoing.
    """
    if type(max_bytes) is not int or max_bytes < 0:
        return None
    try:
        text_path = os.fspath(path)
    except TypeError:
        return None
    if type(text_path) is not str or not text_path \
            or _has_surrogate(text_path):
        return None
    try:
        info = os.lstat(text_path)
    except OSError:
        return None
    if not stat.S_ISREG(info.st_mode) or info.st_size > max_bytes:
        return None
    try:
        fd = os.open(text_path, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0))
        try:
            raw = os.read(fd, info.st_size + 1)
        finally:
            os.close(fd)
    except OSError:
        return None
    if len(raw) > max_bytes:
        return None
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        return None
    ok, parsed = strict_json_loads(text)
    return parsed if ok and type(parsed) is dict else None


def is_own_version_name(name: Any, *, now: Optional[datetime] = None) -> bool:
    """True only for our own past allowlist version stamp names.

    Foreign JSON is never pruned; a future-dated stamp (planted to
    occupy a keep slot and evict real versions) is not counted
    and not deleted either -- it is simply not ours to judge.
    """
    if type(name) is not str:
        return False
    match = _VERSION_NAME.match(name)
    if match is None:
        return False
    try:
        stamp = datetime.strptime(match.group(1), "%Y%m%dT%H%M%S%f")
    except ValueError:
        return False
    current = now if now is not None else datetime.now()
    # One day of clock-skew grace; beyond that it is planted/future.
    return (stamp - current).total_seconds() <= 24 * 3600


def root_path_or_none(value: Any) -> Optional[Path]:
    """Exact bounded root path (str/Path); garbage reads None."""
    if type(value) in (Path, PosixPath, WindowsPath):
        text = str(value)
    elif type(value) is str:
        text = value
    else:
        return None
    if not text.strip() or len(text) > 4096:
        return None
    if any(ord(ch) < 0x20 or ord(ch) == 0x7F for ch in text):
        return None
    try:
        text.encode("utf-8")
    except UnicodeEncodeError:
        return None
    return Path(text)
