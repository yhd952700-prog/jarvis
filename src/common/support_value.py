"""Support draft shape judgement sole authority (support-check).

Residual faces: a container space stringified (secret included)
and rode as the Space identity, garbage stock rows crashed
list/transition, container channel/customer/draft fields reached
the injected sender verbatim, extra stock keys rode read faces,
the ledger was read unbounded, and tampered verdict
indices/lengths/status could crash or misdirect writes.
Ticket adapter/store (ticket-check) and draft text
(draft-check) are not redone; text judgement delegates to
``draft_value``, Space to ``failure_value``.
"""
from __future__ import annotations

from collections.abc import Mapping
from typing import Any, Dict, List, Optional

__all__ = [
    "support_index_or_none",
    "support_indices_or_none",
    "support_len_or_none",
    "support_row_or_none",
    "support_space_or_none",
    "support_verdict_or_none",
]

STATUSES = ("pending_approval", "approved", "rejected", "sent")
TIERS = ("template", "model-gateway")


def support_space_or_none(value: Any) -> Optional[str]:
    from src.common.failure_value import failure_space_or_none

    if isinstance(value, str):
        value = value.strip()
    return failure_space_or_none(value)


def support_verdict_or_none(value: Any) -> Optional[Dict[str, Any]]:
    if not isinstance(value, Mapping):
        return None
    return dict(value)


def support_len_or_none(value: Any, cap: int = 100000) -> Optional[int]:
    if type(value) is not int or type(cap) is not int:
        return None
    return value if 0 <= value <= cap else None


def support_index_or_none(value: Any, count: int) -> Optional[int]:
    if type(count) is not int:
        return None
    index = support_len_or_none(value, max(count - 1, 0))
    return index if index is not None and index < count else None


def support_indices_or_none(value: Any, count: int) -> Optional[List[int]]:
    if type(value) is not list:
        return None
    indices = [support_index_or_none(item, count) for item in value]
    if any(item is None for item in indices):
        return None
    if len(set(indices)) != len(indices):
        return None
    return indices  # type: ignore[return-value]


def support_row_or_none(value: Any) -> Optional[Dict[str, Any]]:
    """Clean known-field draft row; garbage/extra keys dropped."""
    if type(value) is not dict:
        return None
    from src.common.draft_value import (
        draft_body_or_none, draft_label_or_none)

    row_id = draft_label_or_none(value.get("id"))
    space = support_space_or_none(value.get("space_id"))
    channel = draft_label_or_none(value.get("channel"))
    customer = draft_label_or_none(value.get("customer"))
    message = draft_body_or_none(value.get("message"))
    draft = draft_body_or_none(value.get("draft"))
    tier = value.get("tier")
    status = value.get("status")
    if (not row_id or len(row_id) > 128 or space is None
            or channel is None or len(channel) > 256
            or customer is None or len(customer) > 512
            or message is None or len(message) > 100000
            or draft is None or len(draft) > 100000
            or tier not in TIERS or status not in STATUSES):
        return None
    return {"id": row_id, "space_id": space, "channel": channel,
            "customer": customer, "message": message,
            "draft": draft, "tier": tier, "status": status}
