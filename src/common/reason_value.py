"""Decision-reason judgement (reason check 2026-12-26).

Single authority for approval decision reasons.
Gateway payloads already cap reason at 1000 chars
(gate_approvals / approvals), but internal callers
(probation / trial_zone) reach ApprovalWorkflow
directly with no cap and no type check: a list/None
reason flowed into audit details and the ledger
comment column (sqlite binding crash / rollback),
and an unbounded reason bloated the audit chain.
Invalid (non-string, or over the gateway cap after
trimming) reads None so the decision is refused and
stays pending/retryable -- never silently truncated,
which would alter the human evidence.  Valid reasons
are trimmed; whitespace-only reads "".
"""
from __future__ import annotations

from typing import Any, Optional

#: Same cap as gateway reason payloads.
MAX_DECISION_REASON_CHARS = 1000


def decision_reason_or_none(value: Any) -> Optional[str]:
    """Trimmed decision reason, or None when invalid."""
    if not isinstance(value, str):
        return None
    trimmed = value.strip()
    if len(trimmed) > MAX_DECISION_REASON_CHARS:
        return None
    return trimmed
