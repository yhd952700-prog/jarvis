"""MessagePack binary serialization single exit, backed by msgpack (Apache-2.0).

msgpack is the sole authority for MessagePack encoding in Jarvis;
callers must not hand-roll or import msgpack elsewhere. JSON remains
the text format (src/common/json_codec); this exit is for compact
binary payloads only. Fail-closed: unsupported values, non-string
map keys, corrupt bytes, or payloads over the caller's cap return
None, never raise. Only exact round-trip types are accepted
(None/bool/int/float/str/bytes/list/dict with str keys), so what
packs is exactly what unpacks.
"""
from __future__ import annotations

import msgpack

__all__ = ["msgpack_pack", "msgpack_unpack"]

_DEFAULT_MAX_BYTES = 10_000_000


def _valid(value: object, depth: int = 0) -> bool:
    if depth > 100:
        return False
    if value is None or isinstance(value, (bool, int, float, str, bytes)):
        return True
    if isinstance(value, list):
        return all(_valid(item, depth + 1) for item in value)
    if isinstance(value, dict):
        return all(
            isinstance(key, str) and _valid(item, depth + 1)
            for key, item in value.items()
        )
    return False


def _reject_ext(code: int, data: bytes) -> object:
    raise ValueError(f"extension type {code} not accepted")


def msgpack_pack(value: object, *, max_bytes: int = _DEFAULT_MAX_BYTES) -> bytes | None:
    try:
        cap = int(max_bytes)
        if cap < 0 or not _valid(value):
            return None
        packed = msgpack.packb(value, use_bin_type=True)
        if packed is None or len(packed) > cap:
            return None
        return packed
    except Exception:
        return None


def msgpack_unpack(data: bytes, *, max_bytes: int = _DEFAULT_MAX_BYTES) -> object | None:
    if not isinstance(data, (bytes, bytearray, memoryview)):
        return None
    try:
        cap = int(max_bytes)
        raw = bytes(data)
        if cap < 0 or not raw or len(raw) > cap:
            return None
        value = msgpack.unpackb(
            raw,
            raw=False,
            strict_map_key=True,
            ext_hook=_reject_ext,
            max_str_len=cap,
            max_bin_len=cap,
            max_array_len=cap,
            max_map_len=cap,
            max_ext_len=cap,
        )
        return value if _valid(value) else None
    except Exception:
        return None
