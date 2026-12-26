"""Evidence shape sole authority (evidence-check 20261226).

Covers evidence-chain source/claim/run shapes and scholarly
provider payload shapes. Trust-tier/guard/conflict judgement stays
in the TS evidence-chain core; deliverable identity stays in
deliverable_value. Garbage is never str()-ified into evidence: a
repr excerpt, a non-date fetched_at, or a NaN claim value must
never read as valid/supported evidence, and one legacy bad run
row never crashes the whole ledger read.
"""
from __future__ import annotations

import math
import re
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional

MAX_ID = 128
MAX_SPACE = 256
MAX_TEXT = 1000
MAX_TOPIC = 200
MAX_QUESTION = 500
MAX_TITLE = 300
MAX_URL = 2048
MAX_EXCERPT = 2000
MAX_FIELD = 512
MAX_CLAIMS = 200
MAX_SOURCES = 50
MAX_ERRORS = 20
MAX_RUNS_SCAN = 10000
CLAIM_STATUSES = ("supported", "conflict", "not_found", "unverified")
_TOKEN_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:-]*$")


def _has_control(value: str) -> bool:
    return any(ord(ch) < 32 or ord(ch) == 127 for ch in value)


def text_or_empty(value: Any, max_len: int = MAX_FIELD, *,
                  single_line: bool = False) -> str:
    if not isinstance(value, str):
        return ""
    text = value.strip()
    if single_line:
        text = re.sub(r"\s+", " ", text)
    if _has_control(text):
        text = "".join(ch for ch in text
                       if ord(ch) >= 32 and ord(ch) != 127)
    return text[:max_len]


def id_or_empty(value: Any) -> str:
    if not isinstance(value, str):
        return ""
    text = value.strip()
    if not text or len(text) > MAX_ID or not _TOKEN_RE.match(text):
        return ""
    return text


def space_or_empty(value: Any) -> str:
    if not isinstance(value, str):
        return ""
    text = value.strip()
    if not text or len(text) > MAX_SPACE or _has_control(text):
        return ""
    return text


def stamp_or_empty(value: Any, *, fetched: bool = False) -> str:
    """ISO date/datetime only; garbage/far-future fetch stamps are
    not evidence of when a source was fetched."""
    if not isinstance(value, str):
        return ""
    text = value.strip()
    if not text or len(text) > 64 or _has_control(text):
        return ""
    candidate = text[:-1] + "+00:00" if text.endswith(("Z", "z")) else text
    try:
        parsed = datetime.fromisoformat(candidate)
    except ValueError:
        return ""
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    if fetched and parsed > datetime.now(timezone.utc) + timedelta(days=1):
        return ""
    return text


def claim_value_or_none(value: Any) -> Optional[str]:
    if isinstance(value, bool) or value is None:
        return None
    if isinstance(value, int):
        return str(value) if abs(value) <= 2**63 - 1 else None
    if isinstance(value, float):
        return repr(value) if math.isfinite(value) else None
    if isinstance(value, str):
        text = text_or_empty(value, 200, single_line=True)
        return text or None
    return None


def dict_rows(value: Any, cap: int) -> List[Dict[str, Any]]:
    if not isinstance(value, (list, tuple)):
        return []
    return [row for row in value[:cap] if isinstance(row, dict)]


def provider_errors_or_empty(value: Any) -> List[str]:
    if not isinstance(value, (list, tuple)):
        return []
    out = []
    for item in value[:MAX_ERRORS]:
        text = text_or_empty(item, 200, single_line=True)
        if text:
            out.append(text)
    return out


def bounded_int(value: Any, default: int, low: int, high: int) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        return default
    return max(low, min(value, high))


def timeout_or_default(value: Any, default: float = 12.0) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return default
    number = float(value)
    if not math.isfinite(number):
        return default
    return max(0.2, min(number, 120.0))


def _counts_or_empty(value: Any) -> Dict[str, int]:
    if not isinstance(value, dict):
        return {}
    out = {}
    for key, item in list(value.items())[:32]:
        name = text_or_empty(key, 64, single_line=True)
        if name and isinstance(item, int) and not isinstance(item, bool) \
                and 0 <= item <= 1_000_000:
            out[name] = item
    return out


def run_row_or_none(row: Any) -> Optional[Dict[str, Any]]:
    """Clean one stored run row for reading; bad rows are skipped,
    never rewritten, and never crash list/latest/status."""
    if not isinstance(row, dict):
        return None
    run_id = id_or_empty(row.get("run_id"))
    space = space_or_empty(row.get("space_id"))
    if not run_id or not space:
        return None
    claims = []
    for claim in dict_rows(row.get("claims"), MAX_CLAIMS):
        sources = [dict(s) for s in dict_rows(claim.get("sources"),
                                              MAX_SOURCES)]
        status = claim.get("status")
        claims.append({
            **claim,
            "claim_id": id_or_empty(claim.get("claim_id")),
            "text": text_or_empty(claim.get("text"), MAX_TEXT),
            "topic": text_or_empty(claim.get("topic"), MAX_TOPIC),
            "value": claim_value_or_none(claim.get("value")),
            "status": status if status in CLAIM_STATUSES else "unverified",
            "guard_note": text_or_empty(claim.get("guard_note"), 500),
            "sources": sources,
        })
    status = row.get("status")
    return {
        **row,
        "run_id": run_id,
        "space_id": space,
        "task_id": id_or_empty(row.get("task_id")),
        "session_id": id_or_empty(row.get("session_id")),
        "question": text_or_empty(row.get("question"), MAX_QUESTION),
        "status": status if status in CLAIM_STATUSES else "unverified",
        "not_found_reason": text_or_empty(
            row.get("not_found_reason"), 500),
        "claims": claims,
        "conflicts": dict_rows(row.get("conflicts"), MAX_CLAIMS),
        "counts": _counts_or_empty(row.get("counts")),
        "provider_errors": provider_errors_or_empty(
            row.get("provider_errors")),
        "created_at": stamp_or_empty(row.get("created_at")),
        "checked_at": stamp_or_empty(row.get("checked_at")),
    }


def clean_runs(value: Any) -> List[Dict[str, Any]]:
    if not isinstance(value, list):
        return []
    out, seen = [], set()
    for row in value[:MAX_RUNS_SCAN]:
        cleaned = run_row_or_none(row)
        if cleaned is None or cleaned["run_id"] in seen:
            continue
        seen.add(cleaned["run_id"])
        out.append(cleaned)
    return out
