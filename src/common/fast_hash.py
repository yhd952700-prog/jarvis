"""Fast non-cryptographic hash single exit, backed by xxhash (BSD-2-Clause).

xxhash is the sole authority for fast content fingerprinting
(dedupe/cache keys/change detection) in Jarvis; callers must not
import xxhash elsewhere. Cryptographic file hashing stays with the
Go SHA-256 authority (src/common/file_hash.py) -- this exit must
never be used for integrity/security decisions. Fail-closed:
non-bytes/str input or an invalid seed returns None, never raises.
"""
from __future__ import annotations

import xxhash

__all__ = ["fast_hash64", "fast_hash128"]

_MAX_SEED = 2**64 - 1


def _coerce(data: object, seed: object) -> tuple[bytes, int] | None:
    if isinstance(seed, bool) or not isinstance(seed, int):
        return None
    if seed < 0 or seed > _MAX_SEED:
        return None
    if isinstance(data, str):
        return data.encode("utf-8"), seed
    if isinstance(data, (bytes, bytearray, memoryview)):
        return bytes(data), seed
    return None


def fast_hash64(data: object, *, seed: int = 0) -> str | None:
    """XXH3-64 hex digest (16 chars), or None on invalid input."""
    coerced = _coerce(data, seed)
    if coerced is None:
        return None
    payload, seed_value = coerced
    return xxhash.xxh3_64(payload, seed=seed_value).hexdigest()


def fast_hash128(data: object, *, seed: int = 0) -> str | None:
    """XXH3-128 hex digest (32 chars), or None on invalid input."""
    coerced = _coerce(data, seed)
    if coerced is None:
        return None
    payload, seed_value = coerced
    return xxhash.xxh128(payload, seed=seed_value).hexdigest()
