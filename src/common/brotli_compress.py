"""Brotli compression single exit, backed by brotli (MIT).

brotli (Copyright (c) 2009, 2010, 2013-2016 by the Brotli
Authors) is the sole authority for Brotli compression in Jarvis;
callers must not hand-roll or import brotli elsewhere. LZ4 frames
stay with lz4_compress, Zstandard frames with zstd_compress.
Fail-closed: non-bytes input, out-of-range quality, corrupt or
truncated streams, or output exceeding the caller's cap return
None, never raise. Decompression requires an explicit
max_output_size cap and drains the incremental decoder in bounded
chunks, aborting as soon as the cap is exceeded, so a small stream
cannot expand unbounded.
"""
from __future__ import annotations

import brotli

__all__ = ["brotli_compress", "brotli_decompress"]

_MAX_QUALITY = 11


def brotli_compress(data: bytes, quality: int = 5) -> bytes | None:
    if not isinstance(data, (bytes, bytearray, memoryview)):
        return None
    if isinstance(quality, bool) or not isinstance(quality, int):
        return None
    if not (0 <= quality <= _MAX_QUALITY):
        return None
    try:
        return brotli.compress(bytes(data), quality=quality)
    except Exception:
        return None


def brotli_decompress(data: bytes, *, max_output_size: int) -> bytes | None:
    if not isinstance(data, (bytes, bytearray, memoryview)):
        return None
    if isinstance(max_output_size, bool) or not isinstance(
        max_output_size, int
    ):
        return None
    if max_output_size < 0:
        return None
    try:
        decoder = brotli.Decompressor()
        out = bytearray()
        chunk = decoder.process(bytes(data), max_output_size + 1)
        while True:
            if chunk:
                out += chunk
                if len(out) > max_output_size:
                    return None
            if decoder.is_finished():
                return bytes(out)
            chunk = decoder.process(b"", max_output_size + 1)
            if not chunk and not decoder.is_finished():
                # truncated stream: no progress possible
                return None
    except Exception:
        return None
