"""Guard shape judgement sole authority (guard-check 2026-12-27).

Residual path/redirect guard surfaces took tampered shapes
straight through: an evil ``str`` subclass path crashed the
guard with its hook text (secret included) echoed, an evil
root was accepted, a container/None root crashed bare
``TypeError``, an empty root re-checked against the process
cwd, a 100k-char path was accepted, evil header/URL strings
crashed redirect judgement, a NUL-suffixed credential header
name read non-credential (cross-origin would keep it), and
redirect flags read any truthy garbage (``"false"``/``1``/
container) as set. Garbage now fails closed: only exact
bounded text and exact bools cross; nothing echoes.
csv_guard/input_guard/redirect-check-b surfaces not redone.

Guard-check-b 2026-12-28 residual: shadow-whitespace padded
paths/URLs were stripped into a second spelling of the bare
name, and control/bidi characters rode paths and URLs.
Padded or unsafe text now refuses; judgement delegates the
unsafe-text table to payload_value, no local copy.

Guard-check-c 2026-12-28 residual: shadow whitespace inside
a path (``a\\u00a0b.txt``) still posed as a second spelling
beside the regular-space name; only the plain space keeps.
"""
from __future__ import annotations

from typing import Any, Optional

__all__ = [
    "guard_bool",
    "guard_header_name_or_empty",
    "guard_path_or_none",
    "guard_url_or_none",
]

_MAX_PATH_CHARS = 4096
_MAX_URL_CHARS = 8192
_MAX_HEADER_CHARS = 256


def guard_path_or_none(value: Any) -> Optional[str]:
    """Exact bounded non-blank path text only; garbage None.

    Exact ``str`` only (subclass hooks never run), no NUL,
    bounded length. Blank/whitespace-only reads None so an
    empty root can never fall back to cwd/workspace default.
    """
    if type(value) is not str or not value.strip() \
            or value != value.strip() \
            or len(value) > _MAX_PATH_CHARS \
            or any(c.isspace() and c != " " for c in value):
        return None
    from src.common.payload_value import is_unsafe_text
    if is_unsafe_text(value):
        return None
    return value


def guard_url_or_none(value: Any) -> Optional[str]:
    """Exact bounded URL text only; garbage reads None.

    Padded spellings refuse instead of stripping into the
    bare URL; internal whitespace/control/bidi refuse too.
    """
    if type(value) is not str or not value.strip() \
            or value != value.strip() \
            or len(value) > _MAX_URL_CHARS \
            or any(c.isspace() for c in value):
        return None
    from src.common.payload_value import is_unsafe_text
    if is_unsafe_text(value):
        return None
    return value


def guard_header_name_or_empty(value: Any) -> str:
    """Exact bounded header name, control chars folded out.

    Bytes names decode ascii (urllib shape); evil subclasses
    and containers read empty. Control/NUL inside a name is
    stripped before classification so ``X-Api-Key\\x00`` still
    classifies credential instead of slipping cross-origin.
    """
    if isinstance(value, (bytes, bytearray)) \
            and type(value) in (bytes, bytearray):
        try:
            value = bytes(value).decode("ascii")
        except UnicodeDecodeError:
            return ""
    if type(value) is not str or len(value) > _MAX_HEADER_CHARS:
        return ""
    cleaned = "".join(
        c if 0x20 <= ord(c) != 0x7F else "-" for c in value)
    return cleaned.strip()


def guard_bool(value: Any) -> bool:
    """Exact bool only; truthy garbage reads False."""
    return value is True
