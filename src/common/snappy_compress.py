"""Snappy raw-block compression single exit, backed by python-snappy.

python-snappy (BSD-3-Clause, Copyright (c) 2011-2017, Andres
Moreira) is the sole authority for Snappy compression in Jarvis;
callers must not hand-roll or import snappy elsewhere. LZ4 frames
stay with lz4_compress, Zstandard frames with zstd_compress,
Brotli with brotli_compress. This exit covers the raw Snappy
block format only, not the framing format. Fail-closed: non-bytes
input, corrupt or truncated streams, or output exceeding the
caller's cap return None, never raise. Decompression requires an
explicit max_output_size cap; the raw format's varint uncompressed
-length preamble is checked against the cap before decompressing,
so a small stream cannot expand unbounded.
"""
from __future__ import annotations

import snappy

__all__ = ["snappy_compress", "snappy_decompress"]


def snappy_compress(data: bytes) -> bytes | None:
    if not isinstance(data, (bytes, bytearray, memoryview)):
        return None
    try:
        return snappy.compress(bytes(data))
    except Exception:
        return None


def _declared_length(data: bytes) -> int | None:
    """Varint32 uncompressed-length preamble, or None if malformed."""
    result = 0
    for i in range(5):
        if i >= len(data):
            return None
        byte = data[i]
        result |= (byte & 0x7F) << (7 * i)
        if not byte & 0x80:
            if result > 0xFFFFFFFF:
                return None
            return result
    return None


def snappy_decompress(data: bytes, *, max_output_size: int) -> bytes | None:
    if not isinstance(data, (bytes, bytearray, memoryview)):
        return None
    if isinstance(max_output_size, bool) or not isinstance(
        max_output_size, int
    ):
        return None
    if max_output_size < 0:
        return None
    raw = bytes(data)
    declared = _declared_length(raw)
    if declared is None or declared > max_output_size:
        return None
    try:
        out = snappy.uncompress(raw)
    except Exception:
        return None
    if len(out) != declared or len(out) > max_output_size:
        return None
    return out
