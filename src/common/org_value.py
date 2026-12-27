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


def org_capacity(value: Any) -> float:
    """Member capacity pct: finite true number in [0, 1000]."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError("capacity_pct must be a finite number")
    result = float(value)
    if not math.isfinite(result) or result < 0 or result > 1000:
        raise ValueError("capacity_pct out of range")
    return result


def _org_token(value: Any, cap: int) -> Optional[str]:
    if not isinstance(value, str):
        return None
    judged = judge_single_line(value.strip(), cap)
    if not judged or any(ch.isspace() for ch in judged):
        return None
    return judged


def org_domain_input(value: Any) -> Optional[str]:
    """Domain text crossing to the core: bounded single token."""
    return _org_token(value, 253)


def org_email_input(value: Any) -> Optional[str]:
    return _org_token(value, 320)


def org_space_input(value: Any) -> str:
    """Space id text; garbage reads unbound, never repr-riding."""
    return org_id(value)


def org_domain_list(value: Any) -> Optional[list]:
    """Allowlist: bare string is one domain; garbage reads None."""
    if isinstance(value, str):
        judged = org_domain_input(value)
        return [judged] if judged else None
    if not isinstance(value, (list, tuple)) or len(value) > 100:
        return None
    result = []
    for item in value:
        judged = org_domain_input(item)
        if judged is None:
            return None
        result.append(judged)
    return result


def org_matches(result: Any) -> bool:
    """Core match verdict: only canonical True matches."""
    return isinstance(result, dict) and result.get("matches") is True


def org_cli_flag(value: Any) -> bool:
    return value is True
