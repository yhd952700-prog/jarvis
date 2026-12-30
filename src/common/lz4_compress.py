"""LZ4 frame compression single exit, backed by lz4 (BSD-3-Clause).

lz4 (Copyright (c) 2012-2013, Steeve Morin) is the sole authority
for LZ4 frame compression in Jarvis; callers must not hand-roll or
import lz4 elsewhere. Zstandard frames stay with zstd_compress.
Fail-closed: non-bytes input, out-of-range level, corrupt frames,
or output exceeding the caller's cap return None, never raise.
Decompression requires an explicit max_output_size cap and reads
at most cap+1 bytes so a small frame cannot expand unbounded.
"""
from __future__ import annotations

import io

import lz4.frame

__all__ = ["lz4_compress", "lz4_decompress"]

_MAX_LEVEL = 12


def lz4_compress(data: bytes, level: int = 0) -> bytes | None:
    if not isinstance(data, (bytes, bytearray, memoryview)):
        return None
    if isinstance(level, bool) or not isinstance(level, int):
        return None
    if not (0 <= level <= _MAX_LEVEL):
        return None
    try:
        return lz4.frame.compress(bytes(data), compression_level=level)
    except Exception:
        return None


def lz4_decompress(data: bytes, *, max_output_size: int) -> bytes | None:
    if not isinstance(data, (bytes, bytearray, memoryview)):
        return None
    if isinstance(max_output_size, bool) or not isinstance(
        max_output_size, int
    ):
        return None
    if max_output_size < 0:
        return None
    try:
        with lz4.frame.open(io.BytesIO(bytes(data)), "rb") as fh:
            out = fh.read(max_output_size + 1)
        if len(out) > max_output_size:
            return None
        return out
    except Exception:
        return None
