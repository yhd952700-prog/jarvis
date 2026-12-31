"""Experience candidate shape judgement sole authority
(experience-check).

The ExperienceLedger took tampered shapes straight through:
container/garbage ``expires_at`` stored and echoed, past
expiry still read as a live candidate, unbounded text and
newline keys bypassed the gateway caps on the direct API,
a tampered stored row listed verbatim claiming
``status="applied"`` / ``auto_applied=True`` with container
secrets, one bad row (or a non-list ``_rows``) crashed
list/add, a tampered id counter issued duplicate/string/
bool ids, and whitespace-variant keys evaded conflict
detection. Garbage now fails closed; stored rows are
cleaned on read, never rewritten or deleted in place.
"""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Optional

__all__ = [
    "judged_space",
    "judged_field",
    "judged_expires",
    "judged_row",
    "judged_rows",
    "next_id",
]

# Bounds mirror the gateway ExperienceIn caps so the direct
# API cannot bypass them.
_FIELD_CAPS = {"key": 200, "scope": 200, "evidence_ref": 500,
               "text": 4000}
_MAX_ROWS = 10000


def _clean_text(value: Any, cap: int,
                single_line: bool) -> Optional[str]:
    if not isinstance(value, str):
        return None
    text = value.strip()
    if not text or len(text) > cap:
        return None
    if single_line and ("\n" in text or "\r" in text):
        return None
    if any(ord(ch) < 32 and ch not in "\n\t" for ch in text):
        return None
    return text


def judged_space(value: Any) -> Optional[str]:
    """Bounded space claim; garbage reads None."""
    return _clean_text(value, 128, single_line=True)


def judged_field(name: str, value: Any) -> Optional[str]:
    """Bounded candidate field; garbage reads None.

    Labels (key/scope/evidence_ref) are single-line; text
    may span lines within its cap. Values are trimmed so
    whitespace variants cannot evade conflict detection.
    """
    if type(name) is not str:
        return None
    cap = _FIELD_CAPS.get(name)
    if cap is None:
        return None
    return _clean_text(value, cap, single_line=name != "text")


def judged_expires(value: Any) -> tuple[bool, Optional[str]]:
    """(ok, normalised ISO or None); garbage reads not-ok."""
    if value is None:
        return True, None
    if not isinstance(value, str) or len(value) > 64:
        return False, None
    text = value.strip()
    if not text:
        return False, None
    try:
        parsed = datetime.fromisoformat(text)
    except ValueError:
        return False, None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return True, parsed.isoformat()


def _is_expired(expires_at: Optional[str]) -> bool:
    if expires_at is None:
        return False
    parsed = datetime.fromisoformat(expires_at)
    return parsed <= datetime.now(timezone.utc)


def judged_row(row: Any) -> Optional[dict]:
    """Cleaned candidate row; garbage reads None.

    Status/auto_applied are never taken from storage: a
    candidate is never applied, and past expiry reads
    ``expired``, not a live candidate.
    """
    if type(row) is not dict:
        return None
    rid = row.get("id")
    if type(rid) is not int or rid < 1:
        return None
    space = judged_space(row.get("space_id"))
    if space is None:
        return None
    fields = {}
    for name in _FIELD_CAPS:
        cleaned = judged_field(name, row.get(name))
        if cleaned is None:
            return None
        fields[name] = cleaned
    ok, expires_at = judged_expires(row.get("expires_at"))
    if not ok:
        return None
    conflict = row.get("conflict")
    return {
        "id": rid,
        "space_id": space,
        "key": fields["key"],
        "text": fields["text"],
        "evidence_ref": fields["evidence_ref"],
        "scope": fields["scope"],
        "expires_at": expires_at,
        "status": "expired" if _is_expired(expires_at) else "candidate",
        "conflict": conflict if isinstance(conflict, bool) else False,
        "auto_applied": False,
    }


def judged_rows(value: Any) -> list[dict]:
    """Cleaned rows from a stored collection; garbage reads []."""
    if type(value) not in (list, tuple):
        return []
    out = []
    for row in value[:_MAX_ROWS]:
        cleaned = judged_row(row)
        if cleaned is not None:
            out.append(cleaned)
    return out


def next_id(counter: Any, rows: list[dict]) -> int:
    """Next unique positive id; tampered counter cannot
    issue duplicate/string/bool ids."""
    taken = {row["id"] for row in rows if type(row) is dict
             and type(row.get("id")) is int} \
        if type(rows) in (list, tuple) else set()
    candidate = None
    try:
        raw = next(counter)
    except Exception:
        raw = None
    if (type(raw) is int
            and raw >= 1 and raw not in taken):
        candidate = raw
    if candidate is None:
        candidate = (max(taken) + 1) if taken else 1
    return candidate
