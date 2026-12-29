"""Zstandard compression single exit, backed by zstandard (BSD-3-Clause).

zstandard is the sole authority for zstd frame compression in Jarvis;
callers must not hand-roll or import zstandard elsewhere.
Fail-closed: non-bytes input, invalid level, corrupt frames, or
output exceeding the caller's cap return None, never raise.
Decompression requires an explicit max_output_size cap so a small
frame cannot expand unbounded.
"""
from __future__ import annotations

import zstandard

__all__ = ["zstd_compress", "zstd_decompress"]


def zstd_compress(data: bytes, level: int = 3) -> bytes | None:
    if not isinstance(data, (bytes, bytearray, memoryview)):
        return None
    try:
        lvl = int(level)
        if not (-7 <= lvl <= zstandard.MAX_COMPRESSION_LEVEL):
            return None
        return zstandard.ZstdCompressor(level=lvl).compress(bytes(data))
    except Exception:
        return None


def zstd_decompress(data: bytes, *, max_output_size: int) -> bytes | None:
    if not isinstance(data, (bytes, bytearray, memoryview)):
        return None
    try:
        cap = int(max_output_size)
        if cap < 0:
            return None
        out = zstandard.ZstdDecompressor().decompress(bytes(data), max_output_size=cap)
        if len(out) > cap:
            return None
        return out
    except Exception:
        return None
