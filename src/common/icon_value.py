"""Icon boundary judgement (icon check b/c 2026-12-27/28).

Single authority for ICO/PNG byte-shape validity on the
pure-Python surfaces.  The packaging surface refuses to
ship a missing/corrupt app icon (icon-check 20261226)
and the desktop shortcut falls back to the brand ICO
when its icon is corrupt (icon-check-b), but the tray
and window surfaces only probed ``is_file()``: a
truncated/corrupt tray or window ICO stopped the
fallback chain and shipped pointing at a broken icon
instead of the next candidate / placeholder
(icon-check-c).  The container check also accepted
garbage frame payloads (a 1-byte payload, truncated
PNG, dimension-mismatched PNG, overlapping frames,
garbage planes/bit-count/reserved entry bytes), so a
"valid" verdict did not mean Windows could render it.
Tray/window *selection* judgement stays with the TS
cores (``tray.icons`` / ``window.icon``); this
authority only judges bytes a local caller holds, and
the adapters feed its verdict as the hit fact.
"""
from __future__ import annotations
from src.common.policy_value import CONCRETE_PATH_TYPE_NAMES

import binascii
import os
import stat
import struct
from pathlib import Path
from typing import Any
from src.common.policy_value import BINARY_FLAG_VALUES

#: A real multi-size ICO is well under this; anything
#: larger is not an icon we should read into memory.
MAX_ICO_BYTES = 4 * 1024 * 1024
#: Mascot PNG splash art bound (real asset ~83KB).
MAX_PNG_BYTES = 8 * 1024 * 1024
#: ICONDIR + at least one 16-byte entry.
_MIN_ICO_BYTES = 6 + 16
_MAX_FRAMES = 64
_PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"
_BIT_COUNTS = (0, 1, 4, 8, 24, 32)
_DIB_HEADER_SIZES = (40, 52, 56, 108, 124)


def _png_payload_valid(data: bytes, width: int, height: int) -> bool:
    """PNG chunk walk: IHDR first (dims must match when
    *width*/*height* are non-zero), CRCs sound, IEND
    exactly at the end.  No IDAT decoding here."""
    if len(data) < 8 + 25 or not data.startswith(_PNG_SIGNATURE):
        return False
    pos = 8
    seen_ihdr = False
    seen_idat = False
    while pos + 12 <= len(data):
        (length,) = struct.unpack(">I", data[pos:pos + 4])
        kind = data[pos + 4:pos + 8]
        end = pos + 12 + length
        if length > len(data) or end > len(data):
            return False
        body = data[pos + 8:pos + 8 + length]
        (crc,) = struct.unpack(">I", data[pos + 8 + length:end])
        if binascii.crc32(kind + body) & 0xFFFFFFFF != crc:
            return False
        if not seen_ihdr:
            if kind != b"IHDR" or length != 13:
                return False
            png_w, png_h = struct.unpack(">II", body[:8])
            if png_w == 0 or png_h == 0:
                return False
            if width and png_w != width:
                return False
            if height and png_h != height:
                return False
            seen_ihdr = True
        elif kind == b"IDAT":
            seen_idat = True
        elif kind == b"IEND":
            return length == 0 and seen_idat and end == len(data)
        pos = end
    return False


def _dib_payload_valid(data: bytes, width: int, height: int,
                       bit_count: int) -> bool:
    """BITMAPINFOHEADER frame: width matches the entry,
    height is doubled (XOR+AND masks), one plane."""
    if len(data) < 40:
        return False
    (header_size,) = struct.unpack("<I", data[:4])
    if header_size not in _DIB_HEADER_SIZES or header_size > len(data):
        return False
    dib_w, dib_h = struct.unpack("<ii", data[4:12])
    planes, dib_bits = struct.unpack("<HH", data[12:16])
    (compression,) = struct.unpack("<I", data[16:20])
    if planes != 1 or dib_bits not in _BIT_COUNTS or dib_bits == 0:
        return False
    if bit_count and dib_bits != bit_count:
        return False
    if compression not in (0, 3):  # BI_RGB / BI_BITFIELDS
        return False
    if dib_w != width or dib_h != 2 * height:
        return False
    return True


def ico_bytes_valid(value: Any) -> bool:
    """True only for a structurally sound ICO container
    whose frames Windows can actually render.

    Reserved=0, type=1 (icon, not cursor), 1..64
    non-overlapping frames, sane entry fields, and each
    frame payload a dimension-matching PNG (chunk/CRC
    walk) or DIB.  Exact bytes/bytearray only: subclass
    hooks never ride.
    """
    if type(value) not in (bytes, bytearray):
        return False
    data = bytes(value)
    if not _MIN_ICO_BYTES <= len(data) <= MAX_ICO_BYTES:
        return False
    reserved, kind, count = struct.unpack("<HHH", data[:6])
    if reserved != 0 or kind != 1 or not 1 <= count <= _MAX_FRAMES:
        return False
    header_end = 6 + count * 16
    if len(data) < header_end:
        return False
    ranges: list[tuple[int, int]] = []
    for i in range(count):
        entry = data[6 + i * 16:6 + (i + 1) * 16]
        width_b, height_b, _colors, entry_reserved = entry[:4]
        planes, bit_count, size, offset = struct.unpack(
            "<HHII", entry[4:16])
        if entry_reserved != 0 or planes not in BINARY_FLAG_VALUES:
            return False
        if bit_count not in _BIT_COUNTS:
            return False
        if size == 0 or offset < header_end:
            return False
        if offset + size > len(data):
            return False
        ranges.append((offset, offset + size))
        width = width_b or 256
        height = height_b or 256
        payload = data[offset:offset + size]
        if payload.startswith(_PNG_SIGNATURE):
            if not _png_payload_valid(payload, width, height):
                return False
        elif not _dib_payload_valid(payload, width, height, bit_count):
            return False
    ranges.sort()
    return all(ranges[i][1] <= ranges[i + 1][0]
               for i in range(len(ranges) - 1))


def png_bytes_valid(value: Any) -> bool:
    """True only for a bounded, CRC-sound PNG."""
    if type(value) not in (bytes, bytearray):
        return False
    data = bytes(value)
    if not 8 + 25 <= len(data) <= MAX_PNG_BYTES:
        return False
    return _png_payload_valid(data, 0, 0)


def _bounded_file_bytes(path: Any, limit: int) -> bytes | None:
    """Read at most *limit* bytes from a regular file.

    Path subclasses are rebuilt plain (hooks stripped);
    the open is non-blocking where available and the
    descriptor is fstat-checked regular, so a FIFO /
    device swap cannot hang or stream unbounded, and a
    file growing after stat cannot exceed the bound.
    """
    try:
        if type(path) is str:
            target = Path(path)
        elif (type(path).__module__ == "pathlib" and type(path).__name__ in CONCRETE_PATH_TYPE_NAMES):
            target = Path(str(path))
        else:
            return None
        flags = os.O_RDONLY | getattr(os, "O_NONBLOCK", 0)
        flags |= getattr(os, "O_BINARY", 0)
        fd = os.open(target, flags)
        try:
            if not stat.S_ISREG(os.fstat(fd).st_mode):
                return None
            chunks: list[bytes] = []
            remaining = limit + 1
            while remaining > 0:
                chunk = os.read(fd, min(remaining, 1024 * 1024))
                if not chunk:
                    break
                chunks.append(chunk)
                remaining -= len(chunk)
            data = b"".join(chunks)
            return data if len(data) <= limit else None
        finally:
            os.close(fd)
    except (OSError, ValueError, TypeError):
        return None


def ico_file_valid(path: Any) -> bool:
    """True only when *path* is a readable valid ICO file."""
    data = _bounded_file_bytes(path, MAX_ICO_BYTES)
    return data is not None and ico_bytes_valid(data)


def png_file_valid(path: Any) -> bool:
    """True only when *path* is a readable valid PNG file."""
    data = _bounded_file_bytes(path, MAX_PNG_BYTES)
    return data is not None and png_bytes_valid(data)
