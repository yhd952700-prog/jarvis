"""Space membership shape judgement (member-check-b 2026-12-26).

Single authority for what a ``space_memberships`` row may look
like on read and how member-surface arguments are judged.
Principal judgement delegates to ``principal_names`` (canonical
principal, ``role:`` reserved names refused), space-id shape to
``record_value``, role vocabulary to ``company_space.roles``.

Before this, the member faces judged almost nothing beyond the
write-side principal/role: a list ``space_id`` crashed sqlite
binding (ProgrammingError, not a clean miss); legacy rows rode
back raw -- a shadow row ``' human:bob '`` was invisible to bob,
undeletable, and coexisted with a second canonical bob row; a
pre-CHECK ``role='OWNER'``/``'superuser'`` row and a reserved
``role:admin`` admin row listed as members (the reserved row
even resolved and could add members); ``created_at`` inf/text
rode into gateway JSON; ``required_roles='owner'`` was iterated
character by character and refused the owner; and a bare-string
``owners='alice'`` visibility set matched member ``'a'``.

Read faces fail closed without promoting legacy garbage: a row
is a membership only when its stored space_id/principal_id are
already canonical and its role is exactly a Space role; anything
else is skipped (never rewritten, never upgraded into access).
A garbage ``created_at`` reads 0.0.  ``required_roles``: a bare
string is ONE role; specified-but-all-invalid reads ``()`` so
the caller denies instead of allowing any member.
"""
from __future__ import annotations

import math
from typing import Any, Dict, Optional, Tuple

from ..company_space.roles import SPACE_ROLES, parse_space_role
from .principal_names import principal_or_none
from .record_value import record_id_or_none

#: Same epoch ceiling as the other *_value authorities (2100-01-01).
MEMBER_EPOCH_MAX = 4102444800.0


def member_space_id_or_none(value: Any) -> Optional[str]:
    """Bounded single-token space id, or None (empty is invalid)."""
    ident = record_id_or_none(value)
    return ident or None


def member_epoch(value: Any) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return 0.0
    result = float(value)
    if not math.isfinite(result) or result < 0 or result > MEMBER_EPOCH_MAX:
        return 0.0
    return result


def member_row_out(row: Any) -> Optional[Dict[str, Any]]:
    """Clean one stored membership row, or None when it is not a
    canonical membership (legacy shadow/reserved/garbage rows are
    skipped fail-closed, never promoted)."""
    if not isinstance(row, dict):
        return None
    space_id = member_space_id_or_none(row.get("space_id"))
    principal = principal_or_none(row.get("principal_id"))
    role = row.get("role")
    if space_id is None or space_id != row.get("space_id"):
        return None
    if principal is None or principal != row.get("principal_id"):
        return None
    if role not in SPACE_ROLES:
        return None
    out = {"space_id": space_id, "principal_id": principal,
           "role": role, "created_at": member_epoch(row.get("created_at"))}
    if "company_id" in row:
        company_id = member_space_id_or_none(row.get("company_id"))
        if company_id is None or company_id != row.get("company_id"):
            return None
        out["company_id"] = company_id
    return out


def required_roles_or_none(value: Any) -> Optional[Tuple[str, ...]]:
    """Required-role judgement: None = unspecified (any member);
    a bare string is one role; specified-but-all-invalid = ()
    (deny), never silently unspecified."""
    if value is None:
        return None
    if isinstance(value, str):
        if not value.strip():
            return None
        role = parse_space_role(value)
        return (role,) if role else ()
    try:
        items = list(value)
    except TypeError:
        return ()
    if not items:
        return None
    roles = []
    for item in items:
        role = parse_space_role(item)
        if role and role not in roles:
            roles.append(role)
    return tuple(roles)
