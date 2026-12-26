"""Org shape judgement (org-check 2026-12-26).

Single authority for org node/assignment/version/template-pref
shapes.  Legacy rows are read fail-closed: ``is_lead='false'``
(text in an INTEGER column) was bool()-read as True, so a
non-lead rendered as the node lead; a garbage ``sort_order``
crashed the whole tree load; titles/labels were silently
truncated and newline-riding.  Text judgement delegates to
``profile_value`` (single-line authority); flags only accept
canonical True/1.
"""
from __future__ import annotations

import math
from typing import Any, Optional

from .profile_value import judge_single_line, profile_flag, single_line_for_prompt

ORG_KINDS = (
    "company", "business_unit", "branch", "department", "team", "position",
)
SUBJECT_TYPES = ("employee", "human")
MAX_TITLE = 120
MAX_LABEL = 200
MAX_NAME = 200
MAX_DESCRIPTION = 2000


def org_flag(value: Any) -> bool:
    """is_lead/is_primary/hidden: only canonical True/1 is on."""
    return profile_flag(value)


def org_sort_order(value: Any) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        return 0
    return max(-1_000_000, min(1_000_000, value))


def org_seq(value: Any) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        return 0
    return min(value, 10**12)


def org_epoch(value: Any) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return 0.0
    result = float(value)
    if not math.isfinite(result) or result < 0 or result > 4102444800:
        return 0.0
    return result


def org_kind(value: Any) -> str:
    kind = value.strip().lower() if isinstance(value, str) else ""
    return kind if kind in ORG_KINDS else "department"


def org_subject_type(value: Any) -> str:
    kind = value.strip().lower() if isinstance(value, str) else ""
    return kind if kind in SUBJECT_TYPES else "employee"


def org_id(value: Any) -> str:
    """Legacy id cell: bounded single-token string or ""."""
    judged = judge_single_line(value, 200) if isinstance(value, str) else None
    if not judged or any(ch.isspace() for ch in judged):
        return ""
    return judged


def org_text(value: Any, cap: int) -> str:
    """Legacy stored text -> one safe capped line."""
    return single_line_for_prompt(value, cap)


def org_title_or_none(value: Any) -> Optional[str]:
    return judge_single_line(value, MAX_TITLE)


def org_label_or_none(value: Any) -> Optional[str]:
    return judge_single_line(value, MAX_LABEL)
