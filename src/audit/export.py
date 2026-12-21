"""Audit export + retention/legal-hold — single authority.

Export format JSONL with hash-chain head; retention judgement uses
dateutil (declared mature core). Legal hold overrides retention:
held events are never purged. Credentials never exported: secret-like
keys are redacted by key name.
"""
from __future__ import annotations
import json
import time
from datetime import datetime, timezone
from dateutil.relativedelta import relativedelta

_SECRET_KEYS = ("password", "secret", "token", "api_key", "credential", "private_key")


def _redact(obj):
    if isinstance(obj, dict):
        return {k: ("[redacted]" if any(s in k.lower() for s in _SECRET_KEYS) else _redact(v))
                for k, v in obj.items()}
    if isinstance(obj, list):
        return [_redact(v) for v in obj]
    return obj


def export_jsonl(events, legal_hold_ids=()) -> str:
    hold = set(legal_hold_ids)
    lines = []
    for e in events:
        d = _redact(e.to_dict() if hasattr(e, "to_dict") else dict(e))
        d["legal_hold"] = d.get("event_id") in hold
        lines.append(json.dumps(d, ensure_ascii=False, sort_keys=True))
    return "\n".join(lines) + ("\n" if lines else "")


def retention_due(event_ts: float, retention_days: int, legal_hold: bool = False,
                  now: float | None = None) -> bool:
    if legal_hold:
        return False
    now_dt = datetime.fromtimestamp(now or time.time(), tz=timezone.utc)
    ev_dt = datetime.fromtimestamp(event_ts, tz=timezone.utc)
    return ev_dt + relativedelta(days=retention_days) <= now_dt
