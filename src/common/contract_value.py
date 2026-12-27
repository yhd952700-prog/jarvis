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
