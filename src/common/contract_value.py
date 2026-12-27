"""Contract shape judgement sole authority (contract-check 20261226).

Expiry-ledger and contract-review faces: container space/title/
counterparty/text never str()-repr into the ledger, notification
or review output; lead_days only a true bounded int (bool/float/
string/huge refused, never coerced); stored ledger rows read back
through a whitelist so extra token fields never ride list/due/get
or the patrol notification.  Judgement (validation order, due
window, review checklist) stays with the TS cores; this module
only judges shapes.  Single-line text delegates to profile_value,
timestamps to memory_value.
"""
from __future__ import annotations

import os
from datetime import date, datetime
from pathlib import Path
from typing import Any, Optional

from src.common.memory_value import judged_timestamp
from src.common.profile_value import judge_single_line, single_line_for_prompt

MAX_SPACE_CHARS = 128
MAX_LABEL_CHARS = 10000
MAX_LEAD_DAYS = 3650
MAX_REVIEW_TEXT_CHARS = 2_000_000


def space_id_or_empty(value: Any) -> str:
    judged = judge_single_line(value, MAX_SPACE_CHARS)
    return judged if judged is not None else ""


def label_or_none(value: Any) -> Optional[str]:
    """Single-line label; None unset reads "", garbage reads None.

    Overlong labels keep the existing truncation plan (TS caps at
    200), so judgement caps far above it and folds control/bidi
    characters instead of storing forged extra lines.
    """
    if value is None:
        return ""
    if not isinstance(value, str):
        return None
    return single_line_for_prompt(value, MAX_LABEL_CHARS)


def contract_id_or_none(value: Any) -> Optional[str]:
    judged = judge_single_line(value, 128)
    return judged or None


def lead_days_fact(value: Any) -> tuple[str, int]:
    """(state, lead): only a true int within the gateway bound.

    Negative ints stay "ok" so the TS core keeps its lead_negative
    refusal order; bool/float/string/huge are shape errors.
    """
    if isinstance(value, bool) or not isinstance(value, int):
        return "type_error", 0
    if value > MAX_LEAD_DAYS:
        return "value_error", 0
    return "ok", value


def stored_lead_days(value: Any) -> int:
    state, lead = lead_days_fact(value)
    if state != "ok" or lead < 0:
        return 0
    return lead


def date_fact(value: Any) -> tuple[bool, int, Optional[date]]:
    if isinstance(value, datetime):
        return False, 0, None
    if isinstance(value, date):
        return True, value.toordinal(), value
    if not isinstance(value, str) or len(value.strip()) > 32:
        return False, 0, None
    try:
        parsed = date.fromisoformat(value.strip())
    except ValueError:
        return False, 0, None
    return True, parsed.toordinal(), parsed


def date_label(value: Any) -> str:
    """Bounded date text for error messages; garbage never rides."""
    if isinstance(value, str) and len(value) <= 32:
        return repr(value)
    return f"<{type(value).__name__}>"


def store_path_or_none(value: Any) -> Optional[Path]:
    if isinstance(value, str):
        text = value
    elif isinstance(value, os.PathLike):
        try:
            text = os.fspath(value)
        except Exception:  # noqa: BLE001 - shape judgement
            return None
    else:
        return None
    if not isinstance(text, str) or not text or "\x00" in text:
        return None
    return Path(text)


def clean_contract_row(row: Any) -> dict[str, Any]:
    """Whitelist read of a stored ledger row; garbage reads empty."""
    if not isinstance(row, dict):
        return {}
    expires = row.get("expires_on")
    valid, _, parsed = date_fact(expires)
    notified = row.get("notified_for")
    n_valid, _, n_parsed = date_fact(notified)
    status = judge_single_line(row.get("status"), 32)
    return {
        "id": contract_id_or_none(row.get("id")) or "",
        "space_id": space_id_or_empty(row.get("space_id")),
        "title": label_or_none(row.get("title")) or "",
        "counterparty": label_or_none(row.get("counterparty")) or "",
        "expires_on": parsed.isoformat() if valid else "",
        "lead_days": stored_lead_days(row.get("lead_days")),
        "status": status or "",
        "notified_for": n_parsed.isoformat() if n_valid else None,
        "created_at": judged_timestamp(row.get("created_at")),
        "updated_at": judged_timestamp(row.get("updated_at")),
    }


def review_text_or_none(value: Any) -> Optional[str]:
    if value is None:
        return ""
    if not isinstance(value, str):
        return None
    if len(value) > MAX_REVIEW_TEXT_CHARS:
        return None
    if any(0xD800 <= ord(ch) <= 0xDFFF for ch in value):
        return None
    return value


# --- shared dual-engine contract本体 (contract-check-b 20261227) ---
# The 20 core modules bind CoreContract specs in
# src/dual_engine/contract.py; per-core adapters were judged in
# earlier batches but the shared本体 still stringified container
# space ids into the IPC envelope, crashed on unhashable methods
# / bare-string params / non-mapping responses and outcomes,
# echoed unknown methods and transport/sidecar exception text,
# and let garbage envelopes reach the sidecar. Shape judgement
# delegates to failure_value; TS judgement order unchanged.

def judged_contract_space(value: Any) -> Optional[str]:
    """Bounded single-token Space id only; garbage reads None."""
    from src.common.failure_value import failure_space_or_none

    return failure_space_or_none(value)


def judged_contract_method(value: Any, methods: Any) -> Optional[str]:
    from src.common.failure_value import failure_method_or_none

    return failure_method_or_none(value, methods)


def judged_contract_params(value: Any) -> Optional[dict]:
    """Real mapping params, secret-named keys dropped; else None."""
    from src.common.failure_value import failure_params_or_none

    return failure_params_or_none(value)


def contract_error_parts(error: Any, default_message: str) -> dict:
    """Judged error envelope parts; garbage reads neutral defaults."""
    from src.common.failure_value import (
        failure_params_or_none,
        failure_text_or_empty,
    )

    from collections.abc import Mapping

    if not isinstance(error, Mapping):
        return {"name": "Error", "message": default_message,
                "reason": None, "params": {}}
    try:
        name = error.get("name")
        message = error.get("message")
        reason = error.get("reason")
        params = error.get("params")
    except Exception:  # noqa: BLE001 - shape judgement
        return {"name": "Error", "message": default_message,
                "reason": None, "params": {}}
    return {
        "name": failure_text_or_empty(name, 128) or "Error",
        "message": failure_text_or_empty(message) or default_message,
        "reason": failure_text_or_empty(reason, 128) or None,
        "params": failure_params_or_none(params) or {},
    }


# --- contract-review risk verdict refill (risk-check 20261227) ---
# The dual-engine envelope was judged in contract-check-b, but the
# review caller refilled the verdict verbatim: a garbage gate
# action proceeded, container category/risk rode into the output,
# negative offsets wrapped the evidence excerpt, and fake
# high_risk_count/title_len/not_found values rode unchecked.
# Only the TS core's true shape, consistent with the probed
# facts, refills; garbage reads None and the caller refuses
# neutrally. High-risk grading mirrors the TS core table.

_REVIEW_HIGH_CATEGORIES = frozenset({
    "Termination For Convenience", "Non-Compete", "Exclusivity",
    "Uncapped Liability", "IP Ownership Assignment",
})
_REVIEW_EVIDENCE_WINDOW = 60
_REVIEW_TITLE_LIMIT = 120
_REVIEW_MIN_STRIPPED_LEN = 20


def _true_int(value: Any) -> bool:
    return type(value) is int


def review_gate_action_or_none(value: Any,
                               stripped_len: Any) -> Optional[str]:
    """Gate verdict: exact {action}, consistent with the fact."""
    if type(value) is not dict or set(value) != {"action"}:
        return None
    if not _true_int(stripped_len) or stripped_len < 0:
        return None
    expected = ("raise_short" if stripped_len < _REVIEW_MIN_STRIPPED_LEN
                else "ok")
    return expected if value["action"] == expected else None


def review_verdict_or_none(value: Any, *, category_names: Any,
                           categories: Any,
                           title_len: Any) -> Optional[dict]:
    """Review verdict: exact TS shape consistent with probed facts.

    ``categories`` is the probed fact list aligned with
    ``category_names``: each {"hits": [...], "needle_lens": [...]}.
    Findings must be the first-hit categories in checklist order
    with the core's risk grading and evidence window; not_found
    the exact complement; high_risk_count the high findings.
    """
    if type(value) is not dict or set(value) != {
            "action", "title_len", "findings",
            "not_found_categories", "high_risk_count"}:
        return None
    if value["action"] != "ok" or not _true_int(title_len) \
            or title_len < 0:
        return None
    if not _true_int(value["title_len"]) or value["title_len"] != min(
            title_len, _REVIEW_TITLE_LIMIT):
        return None
    names = list(category_names)
    if len(names) != len(categories) \
            or any(type(name) is not str for name in names) \
            or len(set(names)) != len(names):
        return None
    expected_findings = []
    expected_missing = []
    for name, fact in zip(names, categories):
        if type(fact) is not dict:
            return None
        hits, lens = fact.get("hits"), fact.get("needle_lens")
        if type(hits) is not list or type(lens) is not list \
                or len(hits) != len(lens) or not hits \
                or any(not _true_int(hit) or hit < -1 for hit in hits) \
                or any(not _true_int(n) or n <= 0 for n in lens):
            return None
        first = next((i for i, hit in enumerate(hits) if hit >= 0), None)
        if first is None:
            expected_missing.append(name)
            continue
        offset = hits[first]
        expected_findings.append({
            "category": name,
            "risk": "high" if name in _REVIEW_HIGH_CATEGORIES else "review",
            "offset": offset,
            "excerpt_start": max(0, offset - _REVIEW_EVIDENCE_WINDOW),
            "excerpt_end": offset + lens[first] + _REVIEW_EVIDENCE_WINDOW,
        })
    findings = value["findings"]
    if type(findings) is not list \
            or len(findings) != len(expected_findings):
        return None
    for finding, expected in zip(findings, expected_findings):
        if type(finding) is not dict or finding != expected:
            return None
    if value["not_found_categories"] != expected_missing:
        return None
    high = sum(1 for f in expected_findings if f["risk"] == "high")
    if not _true_int(value["high_risk_count"]) \
            or value["high_risk_count"] != high:
        return None
    return {
        "title_len": value["title_len"],
        "findings": expected_findings,
        "not_found_categories": expected_missing,
        "high_risk_count": high,
    }
