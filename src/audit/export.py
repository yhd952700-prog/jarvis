"""Audit export + retention/legal-hold — single authority.

Export format JSONL with hash-chain head; retention judgement uses
dateutil (declared mature core). Legal hold overrides retention:
held events are never purged. Credentials never exported: secret-like
keys are redacted by key name.

Shape judgement (legalhold-check 20261226) delegates to
``src.common.retention_value``: a bare-string hold id is one hold
(never its characters -- that read every held event as unheld),
garbage shapes raise ValueError instead of crashing with
TypeError/AttributeError mid-export, and ``retention_due`` fails
closed (never due) on any garbage input.
"""
from __future__ import annotations
import itertools
import json
import time
from datetime import datetime, timezone
from dateutil.relativedelta import relativedelta

from src.common.audit_value import export_redact_or_none
from src.common.retention_value import (
    epoch_or_none,
    hold_ids_or_none,
    record_id_or_none,
    retention_days_or_none,
)

_MAX_EVENTS = 1_000_000


def _redact(obj, depth=0):
    # Credential judgement delegates to redaction's shared key
    # vocabulary via audit_value (audit-check-b): the old local
    # substring list leaked cookie/otp/pin/dsn/x-api-key and
    # quoted secrets in string values.
    cleaned = export_redact_or_none(obj, depth)
    if cleaned is None and obj is not None:
        raise ValueError("audit export shape invalid")
    return cleaned


def export_jsonl(events, legal_hold_ids=()) -> str:
    hold = None if legal_hold_ids is None else hold_ids_or_none(legal_hold_ids)
    if type(events) in (str, bytes, dict) or events is None:
        raise ValueError("audit export shape invalid")
    try:
        events = list(itertools.islice(iter(events), _MAX_EVENTS + 1))
    except Exception:
        raise ValueError("audit export shape invalid") from None
    if hold is None or len(events) > _MAX_EVENTS:
        raise ValueError("audit export shape invalid")
    hold_set = set(hold)
    lines = []
    seen_ids = set()
    for e in events:
        from .models import AuditLogEvent

        try:
            raw = e.to_dict() if type(e) is AuditLogEvent else e
        except Exception as exc:
            raise ValueError(
                "audit export shape invalid: " + type(exc).__name__
            ) from None
        if type(raw) is not dict:
            raise ValueError("audit export shape invalid: event not a dict")
        d = _redact(raw)
        event_id = d.get("event_id")
        # Canonical identity (legalhold-check-b): a fullwidth/padded
        # spelling judged to the held id but compared raw read
        # unheld, and shadow duplicates rode as two events.
        canonical = (record_id_or_none(event_id)
                     if event_id is not None else None)
        if event_id is not None and canonical is None:
            raise ValueError("audit export shape invalid: event_id shape")
        if canonical is not None:
            if canonical in seen_ids:
                raise ValueError(
                    "audit export shape invalid: duplicate event_id")
            seen_ids.add(canonical)
            d["event_id"] = canonical
        d["legal_hold"] = canonical in hold_set
        try:
            lines.append(json.dumps(
                d, ensure_ascii=False, sort_keys=True))
        except (ValueError, UnicodeEncodeError):
            raise ValueError("audit export shape invalid") from None
    return "\n".join(lines) + ("\n" if lines else "")


def retention_due(event_ts: float, retention_days: int, legal_hold: bool = False,
                  now: float | None = None) -> bool:
    """True only when provably due; garbage/hold reads never due."""
    if legal_hold is True:
        return False
    if legal_hold is not False:
        return False  # garbage flag: fail closed, never coerced
    days = retention_days_or_none(retention_days)
    ev = epoch_or_none(event_ts)
    moment = epoch_or_none(now) if now is not None else time.time()
    if days is None or ev is None or moment is None:
        return False
    now_dt = datetime.fromtimestamp(moment, tz=timezone.utc)
    ev_dt = datetime.fromtimestamp(ev, tz=timezone.utc)
    return ev_dt + relativedelta(days=days) <= now_dt
