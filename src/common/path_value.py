"""Path shape judgement sole authority (path-check 2026-12-27).

Residual path surfaces took tampered shapes straight through:
a store filename ``../../evil`` or an absolute path escaped
the data root, ``workspace="false"`` read as workspace, a
container env-var name was silently ignored, evil ``str``
hooks crashed with their text (secret included) echoed, a
bare-string glob pattern list was split char by char into
false protection hits, garbage glob shapes read unprotected,
dot-path flags read any truthy garbage as set, and a
container ID was ``str()``-quoted into a URL with its secret
riding. Garbage now fails closed: only exact bounded text
crosses, store filenames stay under their root, garbage
glob judgement reads protected, nothing echoes.
path_guard/redirect_guard (guard-check) surfaces not redone.
"""
from __future__ import annotations

import glob as _glob
import re
from pathlib import Path
from typing import Any, Optional

__all__ = [
    "env_name_or_none",
    "exact_bool",
    "glob_pattern_or_none",
    "glob_relpath_or_none",
    "literal_glob_pattern_or_none",
    "path_text_or_none",
    "quote_value_or_none",
    "store_filename_or_none",
]

_MAX_FILENAME_CHARS = 1024
_MAX_PATH_CHARS = 4096
_MAX_PATTERN_CHARS = 1024
_MAX_QUOTE_CHARS = 8192
_ENV_NAME = re.compile(r"[A-Za-z_][A-Za-z0-9_]*\Z")
_DRIVE = re.compile(r"[A-Za-z]:")
_MAX_INT_BITS = 256


def _exact_text(value: Any, limit: int) -> Optional[str]:
    if type(value) is not str or len(value) > limit or "\x00" in value:
        return None
    try:
        value.encode("utf-8")
    except UnicodeEncodeError:
        return None
    return value


def exact_bool(value: Any) -> bool:
    """Exact bool only; truthy garbage reads False."""
    return value is True


def store_filename_or_none(value: Any) -> Optional[str]:
    """Relative store filename that cannot escape its root.

    Exact bounded text, no absolute/drive/backslash form, and
    every ``/`` segment a real name (never ``""``/``.``/``..``),
    so joining it under a data/workspace root stays inside.
    """
    text = _exact_text(value, _MAX_FILENAME_CHARS)
    if text is None or not text.strip() or "\\" in text \
            or text.startswith("/") or _DRIVE.match(text):
        return None
    if any(part in ("", ".", "..") for part in text.split("/")):
        return None
    return text


def path_text_or_none(value: Any) -> Optional[str]:
    """Exact bounded path text (or exact ``Path``); garbage None."""
    if type(value) in (Path,):
        value = str(value)
    elif type(value).__name__ in ("PosixPath", "WindowsPath") \
            and type(value).__module__ == "pathlib":
        value = str(value)
    text = _exact_text(value, _MAX_PATH_CHARS)
    if text is None or not text.strip():
        return None
    return text


def env_name_or_none(value: Any) -> Optional[str]:
    """Exact bounded environment-variable name; garbage None."""
    text = _exact_text(value, 256)
    if text is None or not _ENV_NAME.match(text):
        return None
    return text


def glob_relpath_or_none(value: Any) -> Optional[str]:
    """Exact bounded relative path for glob judgement."""
    return _exact_text(value, _MAX_PATH_CHARS)


def glob_pattern_or_none(value: Any) -> Optional[str]:
    """Exact bounded glob pattern; garbage None (reads protected)."""
    return _exact_text(value, _MAX_PATTERN_CHARS)


def literal_glob_pattern_or_none(name: Any, tail: Any) -> Optional[str]:
    """Glob pattern matching a literal filename plus a pattern tail.

    glob-check 2026-12-27: cleanup helpers interpolated ``target.name``
    unescaped, so ``a[1].db`` deleted sibling ``a1.db.*.tmp`` orphans
    and missed its own, ``key*`` deleted sibling key staging, and the
    secret-store cleanup ``rmtree``-d a sibling directory.  The literal
    name is escaped here (sole authority); garbage reads None and the
    caller skips cleanup fail-closed.
    """
    literal = _exact_text(name, _MAX_FILENAME_CHARS)
    suffix = _exact_text(tail, _MAX_PATTERN_CHARS)
    if not literal or suffix is None or "/" in literal or "\\" in literal:
        return None
    return _glob.escape(literal) + suffix


def quote_value_or_none(value: Any) -> Optional[str]:
    """Exact bounded URL segment text (or exact int ID); garbage None."""
    if type(value) is int:
        if value.bit_length() > _MAX_INT_BITS:
            return None
        return str(value)
    return _exact_text(value, _MAX_QUOTE_CHARS)
