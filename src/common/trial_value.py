"""Trial-zone shape judgement sole authority (trial-check 2026-12-26,
docs/TRIAL-CHECK-20261226.md).

Shape only: bot/approver principals, run id, routine label, the
promotion decision flag, report/output/error/usage bounds and the
on-disk directory key.  Who may decide stays with owner_value via
ApprovalWorkflow, the decision reason with reason_value, cost
estimation with budget._cost_for_usage.

Before this, ``decide_promotion(approved="false")`` was bool()-read
as an approval and promoted the Bot into the formal store; a
pending or already-promoted run could be re-requested, submitting
duplicate approvals and overwriting the approval id; ``_safe_key``
mapped ``a/b`` and ``a-b`` to the same directory (two Bots sharing
one trial dir/report); a list bot_key crashed run_trial; routine /
output / error / usage echo were unbounded into report.json; and a
tampered report.json run_id redirected _save_report writes.
"""
from __future__ import annotations

import hashlib
import json
import math
import re
from typing import Any, Dict, Optional

from .approval_value import approval_id_or_none
from .draft_value import clean_draft_body, draft_label_or_none
from .probation_value import approver_or_none, bot_key_or_none, reason_or_none

__all__ = [
    "approver_or_none", "approval_id_or_none", "bot_key_or_none",
    "reason_or_none", "run_id_or_none", "routine_or_none",
    "decision_or_none", "dir_key", "clean_output", "clean_error",
    "clean_usage", "clean_report",
]

MAX_ROUTINE_CHARS = 500
MAX_OUTPUT_CHARS = 20000
MAX_ERROR_CHARS = 2000
_SAFE_RE = re.compile(r"[A-Za-z0-9_.-]+")
_STATUSES = {"completed", "failed"}
_PROMOTION = {"none", "pending", "promoted", "rejected"}


def run_id_or_none(value: Any) -> Optional[str]:
    text = draft_label_or_none(value)
    if not text or len(text) > 128 or "/" in text or "\\" in text:
        return None
    if text in (".", ".."):
        return None
    return text


def routine_or_none(value: Any) -> Optional[str]:
    text = draft_label_or_none(value)
    if not text or len(text) > MAX_ROUTINE_CHARS:
        return None
    return text


def decision_or_none(value: Any) -> Optional[bool]:
    """Only a real bool decides; "false"/1/None refuse."""
    return value if type(value) is bool else None


def dir_key(value: str) -> str:
    """Directory name: safe keys unchanged (legacy dirs keep working);
    anything lossy gets a hash suffix so distinct keys never collide."""
    if _SAFE_RE.fullmatch(value) and value not in (".", ".."):
        return value
    cleaned = re.sub(r"[^A-Za-z0-9_.-]+", "-", value).strip("-.") or "bot"
    digest = hashlib.sha256(value.encode("utf-8")).hexdigest()[:10]
    return f"{cleaned}-{digest}"


def clean_output(value: Any) -> Any:
    if isinstance(value, str):
        return value[:MAX_OUTPUT_CHARS]
    if value is None or type(value) in (bool, int, float):
        if isinstance(value, float) and not math.isfinite(value):
            return None
        return value
    try:
        encoded = json.dumps(value, ensure_ascii=False)
    except (TypeError, ValueError):
        return clean_draft_body(str(value), MAX_ERROR_CHARS)
    if len(encoded) > MAX_OUTPUT_CHARS:
        return {"truncated": True, "preview": encoded[:MAX_ERROR_CHARS]}
    return json.loads(encoded)


def clean_error(value: Any) -> str:
    return clean_draft_body(value if isinstance(value, str) else "",
                            MAX_ERROR_CHARS)


def _usage_row(row: Any) -> Optional[Dict[str, Any]]:
    if not isinstance(row, dict):
        return None
    clean: Dict[str, Any] = {}
    model = draft_label_or_none(row.get("model"))
    if model and len(model) <= 200:
        clean["model"] = model
    for key in ("tokens_in", "tokens_out", "calls"):
        item = row.get(key)
        if type(item) is int and 0 <= item <= 10 ** 12:
            clean[key] = item
    return clean


def clean_usage(value: Any) -> Dict[str, Any]:
    row = _usage_row(value)
    if row is None:
        return {}
    by_label = value.get("by_label") if isinstance(value, dict) else None
    if isinstance(by_label, dict):
        labels: Dict[str, Any] = {}
        for label, sub in list(by_label.items())[:50]:
            name = draft_label_or_none(label)
            sub_row = _usage_row(sub)
            if name and len(name) <= 200 and sub_row is not None:
                labels[name] = sub_row
        if labels:
            row["by_label"] = labels
    return row


def clean_report(data: Any, bot_key: str,
                 run_id: str) -> Optional[Dict[str, Any]]:
    """Stored report read surface: identity must match the addressed
    bot/run (a tampered or collided report reads as missing), status
    vocabularies are closed, approval/decider fields are judged."""
    if not isinstance(data, dict):
        return None
    if data.get("bot") != bot_key or data.get("run_id") != run_id:
        return None
    report = dict(data)
    if report.get("status") not in _STATUSES:
        report["status"] = "failed"
    if report.get("promotion_status") not in _PROMOTION:
        report["promotion_status"] = "none"
    approval_id = approval_id_or_none(report.get("promotion_approval_id"))
    if approval_id:
        report["promotion_approval_id"] = approval_id
    else:
        report.pop("promotion_approval_id", None)
        if report["promotion_status"] == "pending":
            report["promotion_status"] = "none"
    decided_by = approver_or_none(report.get("promotion_decided_by"))
    if decided_by:
        report["promotion_decided_by"] = decided_by
    else:
        report.pop("promotion_decided_by", None)
    routine = routine_or_none(report.get("routine"))
    report["routine"] = routine or ""
    report["error"] = clean_error(report.get("error"))
    report["output"] = clean_output(report.get("output"))
    for key in ("started_at", "finished_at", "promotion_decided_at"):
        item = report.get(key)
        if not (type(item) in (int, float) and math.isfinite(item)):
            report.pop(key, None)
    return report
