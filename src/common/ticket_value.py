"""Ticket shape judgement sole authority (ticket-check 20261227).

Residual support-ticket surfaces took tampered shapes straight
through: a container space stringified (secret fields included)
into the IPC envelope, a huge space rode, an unhashable method
crashed ``build_request``, an unknown method echoed, bare-string
params crashed, secret-named params rode into the request,
non-mapping responses/errors crashed ``unwrap_response`` while
container error name/message rode repr into the raised error,
transport/sidecar exceptions echoed raw text, a garbage envelope
reached the sidecar, a non-mapping sidecar outcome crashed, and
the store stringified container subject/body/category, stored a
container/huge reporter, crashed on tampered verdicts (caps,
initial status) and on non-mapping stock rows, echoed container
ids/statuses, and read the store file unbounded. Garbage now
fails closed; judgement delegates to ``failure_value`` (params
cleaning drops secret-named keys). Confirm-ticket expiry
(confirm-check), zendesk/hubspot adapters and the TS
support-ticket core (verdict authority) are not redone.
"""
from __future__ import annotations

from collections.abc import Mapping
from typing import Any, Dict, List, Optional

__all__ = [
    "judged_ticket_method",
    "judged_ticket_params",
    "judged_ticket_space",
    "ticket_cap_or_none",
    "ticket_error_parts",
    "ticket_row_or_none",
    "ticket_rows",
    "ticket_text_or_none",
    "ticket_verdict_or_none",
]

STATUSES = ("open", "in_progress", "closed")


def judged_ticket_space(value: Any) -> Optional[str]:
    """Bounded single-token envelope Space; garbage reads None."""
    from src.common.failure_value import failure_space_or_none

    return failure_space_or_none(value)


def judged_ticket_method(value: Any, methods: Any) -> Optional[str]:
    from src.common.failure_value import failure_method_or_none

    return failure_method_or_none(value, methods)


def judged_ticket_params(value: Any) -> Optional[Dict[str, Any]]:
    """Real mapping params, secret-named keys dropped; else None."""
    from src.common.failure_value import failure_params_or_none

    return failure_params_or_none(value)


def ticket_error_parts(error: Any) -> Dict[str, Any]:
    """Judged error parts; neutral message carries the core label."""
    from src.common.failure_value import failure_error_parts

    parts = failure_error_parts(error)
    if parts["message"] == "model failure core refused":
        parts["message"] = "support ticket core refused"
    return parts


def ticket_verdict_or_none(value: Any) -> Optional[Dict[str, Any]]:
    """Real mapping verdict only; garbage reads None."""
    if not isinstance(value, Mapping):
        return None
    return dict(value)


def ticket_text_or_none(value: Any, limit: int = 2000,
                        multiline: bool = False) -> Optional[str]:
    """Bounded real text only; garbage/empty reads None."""
    from src.common.failure_value import (
        failure_multiline_text_or_empty,
        failure_text_or_empty,
    )

    if multiline:
        return failure_multiline_text_or_empty(value, limit) or None
    return failure_text_or_empty(value, limit) or None


def ticket_cap_or_none(value: Any) -> Optional[int]:
    """Real int cap in a sane window; bool/str/huge read None."""
    if isinstance(value, bool) or not isinstance(value, int):
        return None
    return value if 1 <= value <= 100000 else None


def ticket_row_or_none(value: Any) -> Optional[Dict[str, Any]]:
    """Cleaned ticket row; non-mapping/id-less rows read None.

    Only known fields with judged shapes survive the read face;
    the stock file itself is never rewritten by a read.
    """
    if not isinstance(value, Mapping):
        return None
    ticket_id = ticket_text_or_none(value.get("id"), 128)
    if ticket_id is None:
        return None
    history = []
    raw_history = value.get("history")
    if isinstance(raw_history, list):
        for entry in raw_history[:1000]:
            if not isinstance(entry, Mapping):
                continue
            status = entry.get("status")
            at = ticket_text_or_none(entry.get("at"), 64)
            if status in STATUSES and at is not None:
                history.append({"status": status, "at": at})
    status = value.get("status")
    if status not in STATUSES:
        return None
    return {
        "id": ticket_id,
        "subject": ticket_text_or_none(value.get("subject"), 10000) or "",
        "body": ticket_text_or_none(
            value.get("body"), 100000, multiline=True) or "",
        "category": ticket_text_or_none(value.get("category"), 1000)
        or "feedback",
        "reporter": ticket_text_or_none(value.get("reporter"), 256),
        "status": status,
        "created_at": ticket_text_or_none(value.get("created_at"), 64)
        or "",
        "updated_at": ticket_text_or_none(value.get("updated_at"), 64)
        or "",
        "closed_at": ticket_text_or_none(value.get("closed_at"), 64),
        "history": history,
    }


def ticket_rows(value: Any) -> List[Dict[str, Any]]:
    """Cleaned rows only; one bad stock row never poisons reads."""
    if not isinstance(value, list):
        return []
    rows = []
    for item in value[:100000]:
        row = ticket_row_or_none(item)
        if row is not None:
            rows.append(row)
    return rows
