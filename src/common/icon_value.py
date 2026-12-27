"""Icon boundary judgement (icon check b 2026-12-27).

Single authority for ICO byte-shape validity on the
pure-Python surfaces.  The packaging surface already
refuses to ship a missing/corrupt app icon
(icon-check 20261226), but the desktop shortcut only
checked ``is_file()``: a truncated/corrupt
``xiaotie.ico`` (interrupted copy, bad upgrade) was
accepted and the shortcut shipped pointing at a broken
icon instead of falling back to the brand ICO.
Tray/window icon judgement stays with the TS cores
(``tray.icons`` / ``window.icon``); this authority
only judges bytes a local caller already holds.
"""
from __future__ import annotations

import struct
from pathlib import Path
from typing import Any

#: A real multi-size ICO is well under this; anything
#: larger is not an icon we should read into memory.
MAX_ICO_BYTES = 4 * 1024 * 1024
#: ICONDIR + at least one 16-byte entry.
_MIN_ICO_BYTES = 6 + 16
_MAX_FRAMES = 64


def ico_bytes_valid(value: Any) -> bool:
    """True only for a structurally sound ICO container.

    Reserved=0, type=1 (icon, not cursor), 1..64 frames,
    every frame's offset+size inside the buffer and
    non-empty.  Frame payloads may be PNG or DIB; only
    the container shape is judged here.
    """
    if not isinstance(value, (bytes, bytearray)):
        return False
    data = bytes(value)
    if not _MIN_ICO_BYTES <= len(data) <= MAX_ICO_BYTES:
        return False
    reserved, kind, count = struct.unpack("<HHH", data[:6])
    if reserved != 0 or kind != 1 or not 1 <= count <= _MAX_FRAMES:
        return False
    if len(data) < 6 + count * 16:
        return False
    for i in range(count):
        entry = data[6 + i * 16: 6 + (i + 1) * 16]
        size, offset = struct.unpack("<II", entry[8:16])
        if size == 0 or offset < 6 + count * 16:
            return False
        if offset + size > len(data):
            return False
    return True


def ico_file_valid(path: Any) -> bool:
    """True only when *path* is a readable valid ICO file."""
    try:
        target = Path(path)
        if not target.is_file() or target.stat().st_size > MAX_ICO_BYTES:
            return False
        return ico_bytes_valid(target.read_bytes())
    except (OSError, ValueError, TypeError):
        return False
