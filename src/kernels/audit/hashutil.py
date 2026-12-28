"""One canonical serialization for the audit chain, shared by writer and verifier.

The writer hashes an event to produce ``event_hash``; the verifier re-hashes the
stored fields and compares. If those two ever compute their canonical form
differently, the verifier silently stops detecting tampering -- it would compare
two different bytes and report a mismatch on every row, or worse, be "fixed" by
loosening the comparison.

So the canonical form lives in exactly one function and both sides call it.
"""
from __future__ import annotations

from typing import Any, Dict

from src.common import audit_value as _av
from src.common.chain_value import canonical_dict_text, judged_record_dict


def canonical_json(data: Dict[str, Any]) -> str:
    """Deterministic JSON: sorted keys, no incidental whitespace.

    Changing this function invalidates every hash already written. That is
    intentional and must never be done casually -- it is a chain migration, not
    a formatting tweak.
    """
    text = canonical_dict_text(data)
    if text is None:
        raise ValueError("invalid audit chain record shape")
    return text


def event_payload(event) -> Dict[str, Any]:
    """The exact field set that ``event_hash`` commits to.

    Kept next to the canonicalization so the two cannot drift apart.
    """
    def _enum_text(value):
        raw = getattr(value, "value", value)
        return _av.token_or_none(raw, 128)

    eid_ok, eid = _av.optional_token_or_none(
        getattr(event, "event_id", None), 256)
    cid_ok, cid = _av.optional_token_or_none(
        getattr(event, "correlation_id", None), 256)
    event_type = _enum_text(getattr(event, "event_type", None))
    scope = _enum_text(getattr(event, "scope", None))
    principal = _av.audit_principal_or_none(getattr(event, "principal_id", None), 256)
    outcome = _av.token_or_none(getattr(event, "outcome", None), 64)
    ts = getattr(event, "timestamp", None)
    details = judged_record_dict(getattr(event, "details", None))
    if (not eid_ok or not cid_ok or event_type is None or scope is None
            or principal is None or outcome is None or details is None
            or isinstance(ts, bool) or not isinstance(ts, (int, float))
            or ts != ts or abs(ts) == float("inf")):
        raise ValueError("invalid audit event shape")
    return {
        "event_id": eid,
        "event_type": event_type,
        "principal_id": principal,
        "scope": scope,
        "timestamp": ts,
        "correlation_id": cid,
        "outcome": outcome,
        "details": details,
    }
