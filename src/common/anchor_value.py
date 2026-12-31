"""Audit-anchor shape judgement sole authority (anchor-check-b).

Residual anchor surfaces are the kernels/audit external transparency
anchor, transparency log, inclusion-proof notary and RFC 3161 quorum
timestamp.  Probes before this module: a stored quorum bundle with
``threshold=0`` verified True with zero members (the bundle, not the
authority, set the bar); an inclusion proof for an older published
root was built over all later leaves and never verified; negative
root indices wrapped to the latest root; a forged transparency
predecessor whose digest field was copied (never signed or
recomputed) passed linkage; container/empty roots were signed into
the log; garbage receipts and records crashed verify/from_record or
rode repr into stored records (``self_attested="false"`` read True,
bare-string proofs split into characters).

Generic judgement delegates to ``audit_value`` / ``retention_value``
/ ``policy_value``; this module only adds anchor-specific shapes
(hex digests, proof lists, record envelopes, bounded JSONL reads).
Stored bad rows are refused, never rewritten.
"""
from __future__ import annotations

import json
from typing import Any, Optional

from src.common.audit_value import details_copy_or_none, token_or_none
from src.common.policy_value import int_in_range_or_none
from src.common.retention_value import seq_or_none

MAX_PROOF = 64
MAX_RECORDS = 1_000_000
MAX_FILE_BYTES = 64 * 1024 * 1024
MAX_LINE_BYTES = 1024 * 1024
MAX_TOKEN_BYTES = 1024 * 1024
_HEX = frozenset("0123456789abcdef")


def index_or_none(value: Any, cap: int = MAX_RECORDS) -> Optional[int]:
    """Strict int index/seq in [0, cap]; bool/float/str are garbage."""
    return int_in_range_or_none(value, 0, cap)


def count_or_none(value: Any, cap: int = MAX_RECORDS) -> Optional[int]:
    """Strict int count in [1, cap]."""
    return int_in_range_or_none(value, 1, cap)


def hex_digest_or_none(value: Any, hex_len: int = 64) -> Optional[str]:
    """One exact-length lowercase hex digest, else None."""
    if type(value) is not str or len(value) != hex_len:
        return None
    text = value.lower()
    if any(ch not in _HEX for ch in text):
        return None
    return text


def hex_bytes_or_none(value: Any, byte_len: int = 32) -> Optional[bytes]:
    if type(byte_len) is not int:
        return None
    text = hex_digest_or_none(value, byte_len * 2)
    return bytes.fromhex(text) if text is not None else None


def proof_hex_or_none(value: Any) -> Optional[list]:
    """Bounded list of 64-hex sibling digests; a bare string is one
    garbage shape, never a list of characters."""
    if type(value) not in (list, tuple) or len(value) > MAX_PROOF:
        return None
    out = []
    for item in value:
        text = hex_digest_or_none(item)
        if text is None:
            return None
        out.append(text)
    return out


def siblings_or_none(value: Any) -> Optional[list]:
    """Bounded list of 32-byte sibling digests, else None."""
    if type(value) not in (list, tuple) or len(value) > MAX_PROOF:
        return None
    out = []
    for item in value:
        if type(item) not in (bytes, bytearray) or len(item) != 32:
            return None
        out.append(bytes(item))
    return out


def leaves_or_none(value: Any) -> Optional[list]:
    """Bounded list of byte leaves (any nonempty leaf), else None."""
    if type(value) not in (list, tuple) or not value:
        return None
    if len(value) > MAX_RECORDS:
        return None
    out = []
    for item in value:
        if type(item) not in (bytes, bytearray) or not item:
            return None
        if len(item) > MAX_TOKEN_BYTES:
            return None
        out.append(bytes(item))
    return out


def bytes_or_none(value: Any, cap: int = MAX_TOKEN_BYTES) -> Optional[bytes]:
    if type(value) not in (bytes, bytearray) or not value:
        return None
    if len(value) > cap:
        return None
    return bytes(value)


def record_or_none(value: Any, required: set, optional: set = frozenset()):
    """Dict envelope with exactly the known keys, else None.

    Unknown keys (a secret field riding into a stored anchor record)
    are garbage, not history.
    """
    if not isinstance(value, dict):
        return None
    keys = set(value)
    if not required <= keys or keys - required - set(optional):
        return None
    return value


def provenance_or_none(value: Any):
    """Optional bounded JSON provenance dict: ``(ok, copy)``."""
    if value is None:
        return True, None
    cleaned = details_copy_or_none(value)
    return (cleaned is not None), cleaned


def token_text_or_none(value: Any, cap: int = 256) -> Optional[str]:
    if type(cap) is not int:
        return None
    return token_or_none(value, cap)


def signature_text_or_none(value: Any,
                           cap: int = 8192) -> Optional[str]:
    """Canonical base64 signature text, else None (ci35).

    A signature is judged by its encoding shape, not by the
    generic token/secret scan: a random RSA base64 signature
    trips secret-shape patterns roughly 1 in 500 times, so a
    genuine STH was refused as garbage in CI.  Exact str,
    bounded, standard alphabet, canonical padding (decode
    then re-encode is identity)."""
    if type(cap) is not int:
        return None
    if type(value) is not str or not value or len(value) > cap:
        return None
    # Decode/encode via the base64 sole authority (ci36:
    # direct b64decode outside it is an encoding-sweep red).
    from src.common.base64_codec import b64_decode, b64_encode

    try:
        raw = b64_decode(value)
    except (ValueError, TypeError):
        return None
    if not raw or b64_encode(raw) != value:
        return None
    return value


def read_jsonl_records(path: Any, record_type) -> list:
    """Bounded JSONL anchor file: list of judged record dicts.

    Every non-empty line must be one JSON object of the expected
    record type; garbage lines, foreign types, oversize files/lines
    and record floods refuse with ValueError and echo no values.
    """
    import os

    if type(path) is not str:
        try:
            path = os.fspath(path)
        except Exception:
            raise ValueError("anchor file path is invalid") from None
    if type(path) is not str or not path or "\x00" in path:
        raise ValueError("anchor file path is invalid")
    records = []
    total = 0
    with open(path, "rb") as fh:
        while True:
            # Segmented read: iteration would materialise a giant
            # single line whole before the cap check below can refuse.
            raw = fh.readline(MAX_LINE_BYTES + 1)
            if not raw:
                break
            total += len(raw)
            if total > MAX_FILE_BYTES or len(raw) > MAX_LINE_BYTES:
                raise ValueError("anchor file exceeds size bounds")
            line = raw.strip()
            if not line:
                continue
            try:
                obj = json.loads(line.decode("utf-8"))
            except (ValueError, UnicodeDecodeError, RecursionError):
                raise ValueError("anchor file holds a corrupt record") \
                    from None
            types = (record_type,) if isinstance(record_type, str) \
                else tuple(record_type)
            if not isinstance(obj, dict) or obj.get("t") not in types:
                raise ValueError("anchor file holds a foreign record")
            records.append(obj)
            if len(records) > MAX_RECORDS:
                raise ValueError("anchor file exceeds record bounds")
    return records


__all__ = [
    "MAX_PROOF", "MAX_RECORDS", "bytes_or_none", "count_or_none",
    "hex_bytes_or_none", "hex_digest_or_none", "index_or_none",
    "leaves_or_none", "proof_hex_or_none", "provenance_or_none",
    "read_jsonl_records", "record_or_none", "seq_or_none",
    "siblings_or_none", "signature_text_or_none",
    "token_text_or_none",
]
