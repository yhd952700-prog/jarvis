"""Release-archive shape judgement sole authority (archive-check 20261227).

A release archive is untrusted input, yet its member names crossed
unjudged: ``src/./a.txt`` duplicated ``src/a.txt`` past the duplicate
check, ``src/x.txt:evil`` (Windows ADS), reserved device names and
trailing-dot segments were accepted, container/None names crashed
with the raw value echoed, a bare-string ``install_roots="src"``
split into per-char roots ``s``/``r``/``c``, a NaN size ceiling
disabled the zip-bomb cap, FIFO members passed as regular files,
extraction trusted pre-validated relpaths (``../evil`` wrote
outside the root, a symlinked parent directory redirected writes
outside), the copy stream was unbounded against the declared
member size, and the package version marker accepted duplicate
JSON keys plus unbounded control-laden version text. Garbage now
fails closed here; callers raise neutral errors, nothing echoes.
restore/backup/scan judged faces not redone; exact text
delegates path_value.
"""
from __future__ import annotations

import json
import re
from typing import Any, Optional, Tuple

from src.common.path_value import glob_pattern_or_none, glob_relpath_or_none

__all__ = [
    "archive_relpath_or_none",
    "judged_archive_cap_or_none",
    "judged_archive_patterns_or_none",
    "judged_archive_roots_or_none",
    "package_marker_or_none",
    "package_version_or_none",
]

_MAX_SEGMENTS = 128
_MAX_SEGMENT_CHARS = 255
_RESERVED = frozenset(
    {"CON", "PRN", "AUX", "NUL"}
    | {f"COM{i}" for i in range(1, 10)}
    | {f"LPT{i}" for i in range(1, 10)}
)
_CONTROL = re.compile(r"[\x00-\x1f\x7f]")
_VERSION = re.compile(r"[A-Za-z0-9][A-Za-z0-9._+\-]{0,127}\Z")


def archive_relpath_or_none(value: Any) -> Optional[str]:
    """Normalised safe relative archive path; garbage None.

    Exact bounded text only (evil ``str`` hooks never run).
    Backslashes normalise to ``/``; empty and ``.`` segments drop
    (so duplicates compare equal); absolute/drive/``~``/``..``
    forms, ``:`` anywhere (ADS), control characters, trailing
    dot/space segments and Windows reserved device names refuse.
    """
    text = glob_relpath_or_none(value)
    if text is None:
        return None
    raw = text.replace("\\", "/").strip()
    if not raw or raw.startswith(("/", "~")) or _CONTROL.search(raw):
        return None
    parts = []
    for part in raw.split("/"):
        if part in ("", "."):
            continue
        if part == ".." or ":" in part or len(part) > _MAX_SEGMENT_CHARS:
            return None
        if part.endswith((".", " ")):
            return None
        if part.split(".", 1)[0].upper() in _RESERVED:
            return None
        parts.append(part)
    if not parts or len(parts) > _MAX_SEGMENTS:
        return None
    return "/".join(parts)


def _judged_sequence(value: Any) -> Optional[list]:
    if type(value) is str:
        return [value]
    if type(value) in (list, tuple):
        return list(value)
    return None


def judged_archive_roots_or_none(
    value: Any, *, allow_empty: bool = False
) -> Optional[Tuple[str, ...]]:
    """Install roots judged as archive relpaths; garbage None.

    A bare string is one root, never split per character.
    """
    items = _judged_sequence(value)
    if items is None or (not items and not allow_empty) or len(items) > 1024:
        return None
    roots = []
    for item in items:
        root = archive_relpath_or_none(item)
        if root is None:
            return None
        roots.append(root)
    return tuple(roots)


def judged_archive_patterns_or_none(value: Any) -> Optional[Tuple[str, ...]]:
    """Protected patterns: exact bounded text; garbage None.

    A bare string is one pattern, never split per character.
    """
    items = _judged_sequence(value)
    if items is None or len(items) > 1024:
        return None
    patterns = []
    for item in items:
        pattern = glob_pattern_or_none(item)
        if pattern is None or not pattern.strip() or _CONTROL.search(pattern):
            return None
        patterns.append(pattern)
    return tuple(patterns)


def judged_archive_cap_or_none(value: Any, ceiling: int) -> Optional[int]:
    """Exact int cap in ``[1, ceiling]``; bool/NaN/garbage None."""
    if type(value) is not int or not 1 <= value <= ceiling:
        return None
    return value


def package_marker_or_none(raw: Any) -> Optional[dict]:
    """Package marker JSON: duplicate keys/constants refuse."""
    if type(raw) is not bytes or len(raw) > 1024 * 1024:
        return None
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        return None

    def _no_dup(pairs):
        out = {}
        for key, value in pairs:
            if key in out:
                raise ValueError("duplicate marker key")
            out[key] = value
        return out

    def _no_constant(value):
        raise ValueError("non-finite marker constant")

    try:
        parsed = json.loads(text, object_pairs_hook=_no_dup,
                            parse_constant=_no_constant)
    except (ValueError, RecursionError):
        return None
    if type(parsed) is not dict or len(parsed) > 64:
        return None
    return parsed


def package_version_or_none(value: Any) -> Optional[str]:
    """Bounded single-token package version text; garbage None."""
    if type(value) is not str:
        return None
    text = value.strip()
    if not _VERSION.match(text):
        return None
    return text
