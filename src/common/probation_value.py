"""Probation-gate shape judgement sole authority (probation-check-b
2026-12-26, docs/PROBATION-CHECK-B-20261226.md).

Shape only: bot/approver principals, approval id, action
kind/risk/summary bounds, record pending/history containers.
The three-state ladder, streak/promotion and allow/needs_approval/
deny judgement stay with the TS core (sidecar probation-gate);
who may decide stays with owner_value via ApprovalWorkflow, and
the decision reason with reason_value.

Before this, ``ProbationGate.decide(..., approved="false")`` was
bool()-read as an approval and counted toward promotion; a list
approval_id crashed decide/execute/check_dispatch with TypeError;
a list pending/history container crashed authorize *after* the
approval had already been submitted to the workflow (orphan
approval, retry submits another) and crashed decide after the
workflow decision had landed; a list bot_key/summary was
str()-ified into the approval subject/requester/action, and
summary/by/reason text was unbounded into pending/history/audit.
"""
from __future__ import annotations

from typing import Any, Dict, Optional

from .approval_value import approval_id_or_none
from .draft_value import draft_body_or_none, draft_label_or_none
from .principal_names import principal_or_none
from .reason_value import decision_reason_or_none

#: Action kind/risk are enum-like tokens judged by the TS core;
#: shape cap only, vocabulary stays with the core.
MAX_KIND_CHARS = 128
#: Same cap as the approval action summary (approval_value).
MAX_SUMMARY_CHARS = 5000


def bot_key_or_none(value: Any) -> Optional[str]:
    """Bot key as a principal (it becomes the approval requester)."""
    return principal_or_none(value)


def approver_or_none(value: Any) -> Optional[str]:
    """Decider/manual-change actor as a principal, or None."""
    return principal_or_none(value)


def slip_id_or_none(value: Any) -> Optional[str]:
    """Approval slip id token, or None (bad ids read as missing)."""
    return approval_id_or_none(value)


def reason_or_none(value: Any) -> Optional[str]:
    """Decision/manual reason, same authority as approval reasons."""
    return decision_reason_or_none(value)


def action_or_none(value: Any) -> Optional[Dict[str, Any]]:
    """Clean action dict {kind?, risk?, summary?}, or None.

    None reads as the empty action (legacy callers); a non-dict
    action, or a present-but-garbage kind/risk/summary, refuses --
    never str()-ified into the approval text.  Extra keys are
    dropped: pending/history only ever display kind/summary, and
    unbounded caller payloads must not ride into the Bot record.
    """
    if value is None:
        return {}
    if not isinstance(value, dict):
        return None
    clean: Dict[str, Any] = {}
    for key in ("kind", "risk"):
        if key in value and value[key] is not None:
            text = draft_label_or_none(value[key])
            if not text or len(text) > MAX_KIND_CHARS:
                return None
            clean[key] = text
    if "summary" in value and value["summary"] is not None:
        text = draft_body_or_none(value["summary"])
        if not text or len(text) > MAX_SUMMARY_CHARS:
            return None
        clean["summary"] = text
    return clean


def record_containers_ok(record: Any) -> bool:
    """True iff record is a dict whose pending/history containers
    are usable (dict/list or absent).  Checked *before* any
    workflow submit/decide so garbage containers never orphan an
    approval or strand a landed decision."""
    if not isinstance(record, dict):
        return False
    pending = record.get("pending", {})
    history = record.get("history", [])
    return isinstance(pending, dict) and isinstance(history, list)
