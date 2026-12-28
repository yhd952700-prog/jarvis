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

archive-check-b: NFC/NFD duplicates bypassed, Zs-edged and
Windows-illegal or >255-byte segments passed validation only to
fail mid-extract (partial install), roots/patterns kept
normalised duplicates, garbage ``allow_empty``/cap ceilings
crashed or widened, and the marker accepted deep/huge/secret/
non-finite/normalised-duplicate shapes.
"""
from __future__ import annotations

import json
import math
import re
import unicodedata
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
_ILLEGAL_SEGMENT = frozenset('<>:"|?*')
_SUPERSCRIPT = {"\u00b9": "1", "\u00b2": "2", "\u00b3": "3"}
_SENSITIVE_SEGMENTS = frozenset({
    "api", "auth", "bearer", "cookie", "credential", "credentials",
    "key", "otp", "passwd", "password", "private", "secret",
    "session", "token",
})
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
    raw = unicodedata.normalize(
        "NFC", text.replace("\\", "/")).strip()
    if not raw or raw.startswith(("/", "~")) or _CONTROL.search(raw):
        return None
    parts = []
    for part in raw.split("/"):
        if part in ("", "."):
            continue
        if part == ".." or len(part) > _MAX_SEGMENT_CHARS \
                or len(part.encode("utf-8")) > _MAX_SEGMENT_CHARS \
                or _ILLEGAL_SEGMENT.intersection(part):
            return None
        # Windows strips trailing dot/space and cannot create
        # Zs/space-edged or illegal-char names: passing them here
        # only fails mid-extract, leaving a partial install.
        if part[0].isspace() or part[-1].isspace() \
                or part.endswith(".") \
                or any(ch != " " and unicodedata.category(ch) == "Zs"
                       for ch in part):
            return None
        if all(unicodedata.category(ch) in ("Mn", "Me", "Zs")
               for ch in part):
            return None
        stem = part.split(".", 1)[0].rstrip(". ").upper()
        stem = "".join(_SUPERSCRIPT.get(ch, ch) for ch in stem)
        if stem in _RESERVED:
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
    if type(allow_empty) is not bool:
        return None
    items = _judged_sequence(value)
    if items is None or (not items and not allow_empty) or len(items) > 1024:
        return None
    roots = []
    seen = set()
    for item in items:
        root = archive_relpath_or_none(item)
        if root is None:
            return None
        folded = root.casefold()
        if folded not in seen:
            seen.add(folded)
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
    seen = set()
    for item in items:
        pattern = glob_pattern_or_none(item)
        if pattern is None or not pattern.strip() or _CONTROL.search(pattern):
            return None
        pattern = unicodedata.normalize("NFC", pattern.strip())
        folded = pattern.casefold()
        if folded not in seen:
            seen.add(folded)
            patterns.append(pattern)
    return tuple(patterns)


def judged_archive_cap_or_none(value: Any, ceiling: int) -> Optional[int]:
    """Exact int cap in ``[1, ceiling]``; bool/NaN/garbage None."""
    if type(ceiling) is not int or not 1 <= ceiling <= 2 ** 63 - 1:
        return None
    if type(value) is not int or not 1 <= value <= ceiling:
        return None
    return value


def package_marker_or_none(raw: Any) -> Optional[dict]:
    """Package marker JSON: plain bounded copy, garbage None.

    Duplicate (incl. normalised) keys, non-finite or oversized
    numbers, deep/huge shapes and secret-shaped or sensitive
    keys/values refuse; the returned dict is a judged copy.
    """
    from src.common.session_value import secret_shaped_text

    if type(raw) is not bytes or len(raw) > 1024 * 1024:
        return None
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        return None

    def _no_dup(pairs):
        out = {}
        seen = set()
        for key, value in pairs:
            folded = unicodedata.normalize(
                "NFC", key).strip().casefold()
            if folded in seen:
                raise ValueError("duplicate marker key")
            seen.add(folded)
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
    budget = [1000]

    def _judged(value, depth):
        budget[0] -= 1
        if budget[0] < 0 or depth > 8:
            return None, False
        if value is None or type(value) is bool:
            return value, True
        if type(value) is int:
            return (value, True) if value.bit_length() <= 63 \
                else (None, False)
        if type(value) is float:
            return (value, True) if math.isfinite(value) \
                and abs(value) <= 1e15 else (None, False)
        if type(value) is str:
            if len(value) > 4096 or _CONTROL.search(value) \
                    or secret_shaped_text(value):
                return None, False
            return unicodedata.normalize("NFC", value), True
        if type(value) is list:
            out = []
            for item in value:
                judged, ok = _judged(item, depth + 1)
                if not ok:
                    return None, False
                out.append(judged)
            return out, True
        if type(value) is dict:
            out = {}
            for key, item in value.items():
                if len(key) > 128 or _CONTROL.search(key) \
                        or secret_shaped_text(key):
                    return None, False
                segments = {seg for seg in re.split(
                    r"[^A-Za-z0-9]+", key.lower()) if seg}
                if segments & _SENSITIVE_SEGMENTS:
                    return None, False
                judged, ok = _judged(item, depth + 1)
                if not ok:
                    return None, False
                out[unicodedata.normalize("NFC", key)] = judged
            return out, True
        return None, False

    judged, ok = _judged(parsed, 0)
    return judged if ok else None


def package_version_or_none(value: Any) -> Optional[str]:
    """Bounded single-token package version text; garbage None."""
    if type(value) is not str:
        return None
    text = value.strip()
    if not _VERSION.match(text):
        return None
    return text
