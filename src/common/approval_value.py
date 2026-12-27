"""Ai-gate approval judgement sole authority (approval-check-b2
2026-12-26, docs/APPROVAL-CHECK-B2-20261226.md).

Shape judgement for the ``ApprovalWorkflow`` (probation/trial gate)
surface only: subject/action text bounds, risk-level and status
vocabularies, approval id / space id tokens, stored epoch sanity.
Who may decide stays with owner_value, the decision reason with
reason_value, permission-centre cards with permission_value, and
text safety itself with draft_value -- this module only fixes the
approval caps and vocabularies so the write face, the stored-row
read face and the legacy migration judge identically.

Before this, submit accepted a list subject/action (sqlite bind
crash on the ledger, repr in memory), an empty or ``role:``
requester (anyone could then decide the orphan request), a garbage
risk level verbatim, a list space_id str()-ified into a fake Space,
and unbounded newline subjects riding into audit/push titles; a
list request id crashed every read/decide face with TypeError; a
stored ``inf`` created_at crashed workflow startup with
OverflowError; ``approval_space_visible`` split a bare-string
principals argument into characters and matched roles by substring.
"""
from __future__ import annotations

import math
import re
from typing import Any, Optional

from .draft_value import (
    clean_draft_body, clean_draft_label, draft_body_or_none,
    draft_label_or_none)

#: Subject becomes the approval title / push headline: one line.
MAX_SUBJECT_CHARS = 500
#: Action is the human-readable summary of what would run.
MAX_ACTION_CHARS = 5000
#: Same cap as the gateway space_id payload.
MAX_SPACE_ID_CHARS = 200
MAX_APPROVAL_ID_CHARS = 128

RISK_LEVELS = frozenset({"LOW", "MEDIUM", "HIGH", "CRITICAL"})
STATUSES = frozenset({"pending", "approved", "rejected"})

#: Stored epochs outside this band are corruption, not dates
#: (2000-01-01 .. 2100-01-01 UTC); bool is never an epoch.
_MIN_EPOCH = 946684800.0
_MAX_EPOCH = 4102444800.0

_ID_RE = re.compile(r"[^\s\x00-\x1f\x7f]{1,128}")


def subject_or_none(value: Any) -> Optional[str]:
    """Non-empty single-line subject within cap, or None."""
    text = draft_label_or_none(value)
    if not text or len(text) > MAX_SUBJECT_CHARS:
        return None
    return text


def action_or_none(value: Any) -> Optional[str]:
    """Non-empty action summary within cap, or None."""
    text = draft_body_or_none(value)
    if not text or len(text) > MAX_ACTION_CHARS:
        return None
    return text


def space_id_or_none(value: Any) -> Optional[str]:
    """Space id token, "" for unset/legacy, None when invalid.

    Callers distinguish unset (legacy visibility rules) from a
    garbage space claim (fail closed, never a repr Space).
    """
    if value is None:
        return ""
    text = draft_label_or_none(value)
    if text is None or len(text) > MAX_SPACE_ID_CHARS:
        return None
    if any(ch.isspace() for ch in text):
        return None
    return text


def approval_id_or_none(value: Any) -> Optional[str]:
    """Approval id token, or None (bad ids read as missing)."""
    if not isinstance(value, str):
        return None
    text = value.strip()
    return text if _ID_RE.fullmatch(text) else None


def risk_level_or_none(value: Any) -> Optional[str]:
    """Canonical risk level, or None for unknown/garbage."""
    if not isinstance(value, str):
        return None
    level = value.strip().upper()
    return level if level in RISK_LEVELS else None


def stored_risk_level(value: Any) -> str:
    """Stored risk read: unknown reads HIGH, never LOW.

    A corrupted risk cell must not present a gate request as
    low-risk to the human deciding it.
    """
    return risk_level_or_none(value) or "HIGH"


def status_or_none(value: Any) -> Optional[str]:
    """Canonical approval status, or None for unknown/garbage."""
    if not isinstance(value, str):
        return None
    status = value.strip().lower()
    return status if status in STATUSES else None


def epoch_or_none(value: Any) -> Optional[float]:
    """Finite in-band epoch float, or None (bool/inf/huge refuse)."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    try:
        epoch = float(value)
    except (OverflowError, ValueError):
        return None
    if not math.isfinite(epoch) or not _MIN_EPOCH <= epoch <= _MAX_EPOCH:
        return None
    return epoch


def clean_stored_subject(value: Any) -> str:
    """Stored subject read: one bounded clean line, "" if none."""
    return clean_draft_label(value, MAX_SUBJECT_CHARS)


def clean_stored_action(value: Any) -> str:
    """Stored action read: bounded clean body, "" if none."""
    return clean_draft_body(value, MAX_ACTION_CHARS)


#: Desktop approval-binding record caps (approval-check-c).
MAX_BINDING_KIND_CHARS = 64
MAX_FINGERPRINT_CHARS = 256
_BINDING_TEXT_FIELDS = (
    ("session_id", MAX_SPACE_ID_CHARS, True),
    ("space_id", MAX_SPACE_ID_CHARS, True),
    ("bot_key", MAX_SPACE_ID_CHARS, True),
    ("kind", MAX_BINDING_KIND_CHARS, False),
    ("fingerprint", MAX_FINGERPRINT_CHARS, False),
)


def binding_record_or_none(value: Any) -> Optional[dict]:
    """Canonical desktop approval-binding record, or None.

    Whitelist only: extra keys (token/approval_id/...) never ride
    into the binding file or back out of it. ``consumed`` must be
    a real bool -- ``"false"`` read truthy once marked a fresh
    binding already consumed. Identity fields are text tokens,
    never containers whose repr could match a repr-shaped claim.
    """
    if not isinstance(value, dict):
        return None
    out: dict = {}
    for name, cap, allow_empty in _BINDING_TEXT_FIELDS:
        raw = value.get(name, "")
        if not isinstance(raw, str):
            return None
        text = raw.strip()
        if len(text) > cap or any(ch.isspace() for ch in text):
            return None
        if not text and not allow_empty:
            return None
        out[name] = text
    created = value.get("created_at")
    if created is not None:
        created = epoch_or_none(created)
        if created is None:
            return None
        out["created_at"] = created
    expires = epoch_or_none(value.get("expires_at"))
    if expires is None:
        return None
    out["expires_at"] = expires
    consumed = value.get("consumed", False)
    if not isinstance(consumed, bool):
        return None
    out["consumed"] = consumed
    consumed_at = value.get("consumed_at")
    if consumed_at is not None:
        consumed_at = epoch_or_none(consumed_at)
        if consumed_at is None:
            return None
        out["consumed_at"] = consumed_at
    return out
