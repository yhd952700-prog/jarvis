"""Trial-zone shape judgement sole authority (trial-check 2026-12-26,
trial-check-b 2026-12-28; docs/TRIAL-CHECK-20261226.md,
docs/TRIAL-CHECK-B-20261228.md).

Shape only: bot/approver principals, run id, routine label, the
promotion decision flag, report/output/error/usage bounds and the
on-disk directory key.  Who may decide stays with owner_value via
ApprovalWorkflow, the decision reason with reason_value, cost
estimation with budget._cost_for_usage, secret/enum-fold/timestamp
judgement with probation_value (delegated, no local copies).

Before check-b, a shadow-spelled stock ``promotion_status`` read
``none`` so a pending/promoted run could be re-requested (duplicate
approval); unknown report fields (secret text, unbounded blobs),
a tampered estimated_cost/run_dir and negative/far-future
timestamps rode the read surface and were re-saved; executor
output/error and usage model text carried secret (exact, split
and shadow-spelled) into report.json; shadow usage token keys
were ignored and read as a complete zero cost; dir_key returned
Windows-reserved/trailing-dot/over-long names verbatim and
``Bot1``/``bot1`` collided on case-insensitive filesystems;
deep/giant-int output crashed the report save.
"""
from __future__ import annotations

import hashlib
import itertools
import json
import math
import re
from typing import Any, Dict, Optional, Tuple

from .approval_value import approval_id_or_none
from .draft_value import clean_draft_body, draft_label_or_none
from .principal_names import shadow_fold_text, strip_shadow_glyphs
from .probation_value import (
    _fold_token, _secret_text, approver_or_none, bot_key_or_none,
    reason_or_none, timestamp_or_none)
from .redaction import redact_text
from src.common.policy_value import exact_bool_or_none as _exact_bool_or_none
decision_or_none = _exact_bool_or_none  # sole authority: policy_value.exact_bool_or_none (ci-other-cluster-a21)

__all__ = [
    "approver_or_none", "approval_id_or_none", "bot_key_or_none",
    "reason_or_none", "run_id_or_none", "routine_or_none",
    "decision_or_none", "dir_key", "clean_output", "clean_error",
    "clean_usage", "usage_judged", "clean_report",
]

MAX_ROUTINE_CHARS = 500
MAX_OUTPUT_CHARS = 20000
MAX_ERROR_CHARS = 2000
MAX_DIR_KEY_CHARS = 100
_SAFE_RE = re.compile(r"[A-Za-z0-9_.-]+")
_RUN_ID_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]*")
_STATUSES = {"completed", "failed"}
_PROMOTION = {"none", "pending", "promoted", "rejected"}
_WINDOWS_RESERVED = frozenset(
    {"con", "prn", "aux", "nul", "clock$"}
    | {f"com{i}" for i in range(1, 10)}
    | {f"lpt{i}" for i in range(1, 10)})
_USAGE_KEYS = {"model", "tokens_in", "tokens_out", "calls", "by_label"}
_SENSITIVE_KEY_PARTS = ("api_key", "apikey", "token", "secret",
                        "password", "credential", "private_key")


def _reserved_stem(text: str) -> bool:
    return text.split(".", 1)[0].casefold() in _WINDOWS_RESERVED


def run_id_or_none(value: Any) -> Optional[str]:
    """Canonical run id; a shadow spelling is the same run, edge
    punctuation/ADS/reserved spellings refuse (check-b)."""
    if type(value) is not str or len(value) > 256:
        return None
    text = shadow_fold_text(strip_shadow_glyphs(value)).strip()
    if not text or len(text) > 128 or not _RUN_ID_RE.fullmatch(text):
        return None
    if text.endswith(".") or ".." in text or _reserved_stem(text):
        return None
    return text


def routine_or_none(value: Any) -> Optional[str]:
    if type(value) is not str:
        return None
    text = draft_label_or_none(value)
    if not text or len(text) > MAX_ROUTINE_CHARS or _secret_text(text):
        return None
    return text




def dir_key(value: str) -> str:
    """Directory name: plain lowercase safe keys unchanged (legacy
    dirs keep working); anything lossy, Windows-reserved,
    trailing-dot, over-long or case-variant gets a hash suffix so
    distinct keys never collide, including on case-insensitive
    filesystems (check-b: Bot1/bot1 shared one dir on Windows)."""
    if not isinstance(value, str):
        return "bot"
    value = str.__str__(value)
    if (_SAFE_RE.fullmatch(value) and value == value.casefold()
            and not value.endswith(".") and ".." not in value
            and not _reserved_stem(value)
            and len(value) <= MAX_DIR_KEY_CHARS):
        return value
    cleaned = re.sub(r"[^A-Za-z0-9_.-]+", "-", value).strip("-.") or "bot"
    cleaned = cleaned[:80].rstrip("-.") or "bot"
    digest = hashlib.sha256(
        value.encode("utf-8", "surrogatepass")).hexdigest()[:10]
    return f"{cleaned}-{digest}"


def _clean_text(value: str, cap: int) -> str:
    if _secret_text(value):
        return "[redacted]"
    cleaned = clean_draft_body(redact_text(value), cap)
    return "[redacted]" if _secret_text(cleaned) else cleaned


def _clean_node(value: Any, depth: int, budget: list) -> Any:
    budget[0] -= 1
    if budget[0] < 0 or depth > 20:
        return None
    if value is None or type(value) is bool:
        return value
    if type(value) is int:
        return value if abs(value) <= 10 ** 18 else None
    if type(value) is float:
        return value if math.isfinite(value) else None
    if type(value) is str:
        return _clean_text(value, MAX_OUTPUT_CHARS)
    if type(value) is list:
        return [_clean_node(item, depth + 1, budget)
                for item in itertools.islice(value, 1000)]
    if type(value) is dict:
        out: Dict[str, Any] = {}
        seen = set()
        for key, item in itertools.islice(value.items(), 10000):
            if len(out) >= 200:
                break
            if type(key) is not str:
                continue
            name = draft_label_or_none(key)
            if not name or len(name) > 200 or _secret_text(name):
                continue
            folded = _fold_token(name)
            if folded in seen or any(
                    part in folded for part in _SENSITIVE_KEY_PARTS):
                continue
            seen.add(folded)
            out[name] = _clean_node(item, depth + 1, budget)
        return out
    return None


def clean_output(value: Any) -> Any:
    """Exact-type bounded output; secret/bidi text never lands in
    report.json, deep/giant shapes read bounded markers (check-b)."""
    cleaned = _clean_node(value, 0, [10000])
    if type(cleaned) is str:
        return cleaned
    try:
        encoded = json.dumps(cleaned, ensure_ascii=False)
    except (TypeError, ValueError, RecursionError):
        return None
    if len(encoded) > MAX_OUTPUT_CHARS:
        return {"truncated": True, "preview": encoded[:MAX_ERROR_CHARS]}
    return cleaned


def clean_error(value: Any) -> str:
    if type(value) is not str:
        return ""
    return _clean_text(value, MAX_ERROR_CHARS)


def _usage_row(row: Any) -> Tuple[Optional[Dict[str, Any]], bool]:
    if type(row) is not dict:
        return None, False
    clean: Dict[str, Any] = {}
    shape_ok = True
    seen: Dict[str, Any] = {}
    conflicted = set()
    for key, item in itertools.islice(row.items(), 10000):
        if type(key) is not str:
            shape_ok = False
            continue
        canonical = _fold_token(key)
        if canonical not in _USAGE_KEYS or canonical == "by_label":
            continue
        if canonical in seen:
            if seen[canonical] != item:
                shape_ok = False
                conflicted.add(canonical)
                clean.pop(canonical, None)
            continue
        seen[canonical] = item
        if canonical == "model":
            model = draft_label_or_none(item) \
                if type(item) is str else None
            if model and len(model) <= 200 and not _secret_text(model):
                clean["model"] = model
            else:
                shape_ok = False
        elif type(item) is int and 0 <= item <= 10 ** 12:
            clean[canonical] = item
        else:
            shape_ok = False
    return clean, shape_ok and not conflicted


def usage_judged(value: Any) -> Tuple[Dict[str, Any], bool]:
    """Judged usage plus shape completeness: shadow token keys fold
    to the canonical field, a conflicting/garbage known field reads
    incomplete, never a complete zero cost (check-b)."""
    row, shape_ok = _usage_row(value)
    if row is None:
        return {}, False
    by_label = None
    for key, item in itertools.islice(value.items(), 10000):
        if type(key) is str and _fold_token(key) == "by_label":
            if by_label is not None and by_label != item:
                shape_ok = False
                by_label = None
                break
            by_label = item
    if by_label is not None:
        if type(by_label) is not dict:
            shape_ok = False
        else:
            labels: Dict[str, Any] = {}
            seen = set()
            for label, sub in itertools.islice(by_label.items(), 10000):
                if len(labels) >= 50:
                    break
                if type(label) is not str:
                    shape_ok = False
                    continue
                name = draft_label_or_none(label)
                if not name or len(name) > 200 or _secret_text(name):
                    shape_ok = False
                    continue
                folded = _fold_token(name)
                if folded in seen:
                    continue
                seen.add(folded)
                sub_row, sub_ok = _usage_row(sub)
                shape_ok = shape_ok and sub_ok
                if sub_row is not None:
                    labels[name] = sub_row
            if labels:
                row["by_label"] = labels
    return row, shape_ok


def clean_usage(value: Any) -> Dict[str, Any]:
    return usage_judged(value)[0]


def _clean_cost(value: Any) -> Dict[str, Any]:
    if type(value) is not dict:
        return {"cost": 0.0, "complete": False,
                "unknown_calls": 0, "usage": {}}
    cost = value.get("cost")
    complete = value.get("complete")
    unknown = value.get("unknown_calls")
    judged_complete = complete if type(complete) is bool else False
    if type(cost) in (int, float) and math.isfinite(cost) \
            and 0 <= cost <= 10 ** 12:
        judged_cost = float(cost)
    else:
        judged_cost, judged_complete = 0.0, False
    if type(unknown) is int and 0 <= unknown <= 10 ** 12:
        judged_unknown = unknown
    else:
        judged_unknown, judged_complete = 0, False
    usage, shape_ok = usage_judged(value.get("usage"))
    return {"cost": judged_cost,
            "complete": judged_complete and shape_ok,
            "unknown_calls": judged_unknown, "usage": usage}


def clean_report(data: Any, bot_key: str,
                 run_id: str) -> Optional[Dict[str, Any]]:
    """Stored report read surface: identity must match the addressed
    bot/run (shadow spellings fold to the same identity), status
    vocabularies fold shadow spellings to the same state, and only
    whitelisted judged fields ride (check-b: unknown fields, a
    tampered cost/run_dir and garbage timestamps never ride or
    get re-saved)."""
    if type(data) is not dict:
        return None
    if bot_key_or_none(data.get("bot")) != bot_key \
            or run_id_or_none(data.get("run_id")) != run_id:
        return None
    status = _fold_token(data["status"]) \
        if type(data.get("status")) is str else ""
    promotion = _fold_token(data["promotion_status"]) \
        if type(data.get("promotion_status")) is str else ""
    report: Dict[str, Any] = {
        "run_id": run_id,
        "bot": bot_key,
        "routine": routine_or_none(data.get("routine")) or "",
        "status": status if status in _STATUSES else "failed",
        "error": clean_error(data.get("error")),
        "output": clean_output(data.get("output")),
        "estimated_cost": _clean_cost(data.get("estimated_cost")),
        "promotion_status": promotion if promotion in _PROMOTION
        else "none",
    }
    approval_id = approval_id_or_none(data.get("promotion_approval_id"))
    if approval_id and report["promotion_status"] != "none":
        report["promotion_approval_id"] = approval_id
    elif report["promotion_status"] == "pending":
        report["promotion_status"] = "none"
    # ci40 RMW: a concurrent writer's note is a legitimate
    # report field; judged prose rides, unknown/secret
    # fields still never re-save.
    from src.common.history_value import history_text_or_none

    note = history_text_or_none(data.get("note"), 2000) \
        if type(data.get("note")) is str else None
    if note:
        report["note"] = note
    decided_by = approver_or_none(data.get("promotion_decided_by"))
    if decided_by:
        report["promotion_decided_by"] = decided_by
    for key in ("started_at", "finished_at", "promotion_decided_at"):
        stamp = timestamp_or_none(data.get(key))
        if stamp is not None:
            report[key] = stamp
    if "started_at" in report and "finished_at" in report \
            and report["finished_at"] < report["started_at"]:
        del report["finished_at"]
    return report
