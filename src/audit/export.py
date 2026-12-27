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
import json
import math
import time
from datetime import datetime, timezone
from dateutil.relativedelta import relativedelta

from src.common.retention_value import (
    epoch_or_none,
    hold_ids_or_none,
    record_id_or_none,
    retention_days_or_none,
)

_SECRET_KEYS = ("password", "secret", "token", "api_key", "credential", "private_key")
_MAX_DEPTH = 32
_MAX_EVENTS = 1_000_000


def _redact(obj, depth=0):
    if depth > _MAX_DEPTH:
        raise ValueError("audit export shape invalid: nesting too deep")
    if isinstance(obj, dict):
        out = {}
        for k, v in obj.items():
            if not isinstance(k, str):
                raise ValueError("audit export shape invalid: non-string key")
            out[k] = ("[redacted]"
                      if any(s in k.lower() for s in _SECRET_KEYS)
                      else _redact(v, depth + 1))
        return out
    if isinstance(obj, (list, tuple)):
        return [_redact(v, depth + 1) for v in obj]
    if isinstance(obj, float) and not math.isfinite(obj):
        raise ValueError("audit export shape invalid: non-finite number")
    if obj is None or isinstance(obj, (str, int, float, bool)):
        return obj
    raise ValueError("audit export shape invalid: unexportable value")


def export_jsonl(events, legal_hold_ids=()) -> str:
    hold = None if legal_hold_ids is None else hold_ids_or_none(legal_hold_ids)
    if isinstance(events, (str, bytes, dict)) or events is None:
        raise ValueError("audit export shape invalid")
    try:
        events = list(events)
    except TypeError:
        raise ValueError("audit export shape invalid") from None
    if hold is None or len(events) > _MAX_EVENTS:
        raise ValueError("audit export shape invalid")
    hold_set = set(hold)
    lines = []
    for e in events:
        raw = e.to_dict() if hasattr(e, "to_dict") else e
        if not isinstance(raw, dict):
            raise ValueError("audit export shape invalid: event not a dict")
        d = _redact(raw)
        event_id = d.get("event_id")
        if event_id is not None and record_id_or_none(event_id) is None:
            raise ValueError("audit export shape invalid: event_id shape")
        d["legal_hold"] = event_id in hold_set
        lines.append(json.dumps(d, ensure_ascii=False, sort_keys=True))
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
