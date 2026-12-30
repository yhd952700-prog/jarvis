"""CBOR (RFC 8949) binary serialization single exit, backed by cbor2.

cbor2 (MIT) is the sole authority for CBOR encoding in Jarvis;
callers must not hand-roll or import cbor2 elsewhere. JSON remains
the text format (src/common/json_codec) and MessagePack its own
binary format (src/common/msgpack_codec); this exit is only for
CBOR payloads (e.g. WebAuthn/COSE-style data), no dual authority.
Fail-closed: unsupported values, non-string map keys, tagged/rich
types, corrupt bytes, or payloads over the caller's cap return
None, never raise. Only exact round-trip types are accepted
(None/bool/int/float/str/bytes/list/dict with str keys), so what
packs is exactly what unpacks. Daily entry (workbench) is still
owed -- this exit alone is not a user-facing completion.
"""
from __future__ import annotations

import cbor2

__all__ = ["cbor_pack", "cbor_unpack"]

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


def cbor_pack(value: object, *, max_bytes: int = _DEFAULT_MAX_BYTES) -> bytes | None:
    try:
        cap = int(max_bytes)
        if cap < 0 or not _valid(value):
            return None
        packed = cbor2.dumps(value)
        if len(packed) > cap:
            return None
        return packed
    except Exception:
        return None


def cbor_unpack(data: bytes, *, max_bytes: int = _DEFAULT_MAX_BYTES) -> object | None:
    if not isinstance(data, (bytes, bytearray, memoryview)):
        return None
    try:
        cap = int(max_bytes)
        raw = bytes(data)
        if cap < 0 or not raw or len(raw) > cap:
            return None
        value = cbor2.loads(raw)
        return value if _valid(value) else None
    except Exception:
        return None
