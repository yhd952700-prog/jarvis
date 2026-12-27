"""Space/company shape judgement (space-check 2026-12-27).

Single authority for what a Space/company row may look like on
read and how Space-surface arguments are judged.  Principal
judgement delegates to ``principal_names``, space-id shape to
``member_value``/``record_value``, label text to
``catalog_value``, wall intro/task shapes to ``wall_value``,
role vocabulary to ``company_space.roles``.

Before this, the Space body judged almost nothing beyond the
owner/member faces: a 100k or newline company name landed, an
evil str subclass name crashed create/rename with its secret
hook text, container company/space/legacy ids crashed sqlite
binding, stored garbage rows (blob name, ``role:`` owner, inf
epochs, 5k names) rode back raw from list/get, the legacy
store ``str()``-ified container names/intros into secret
reprs, legacy ``add_task`` wrote status/assignee swapped,
the converged adapter split a bare-string principals value
character by character (``"alice"`` saw account ``"a"``'s
Space), ``dry_run="false"`` read as a dry run, and one
garbage legacy row killed the whole migration batch.

Write faces refuse garbage without echo.  Read faces skip
rows that are not canonical Spaces fail-closed (never
rewritten, never promoted into visibility); garbage epochs
read 0.0.  Legacy wall rows written with swapped
status/assignee read back un-swapped only when the swap is
unambiguous (status outside the vocabulary, assignee inside
it); the stored row itself is never rewritten.
"""

from __future__ import annotations

from typing import Any, Dict, Optional

from ..company_space.roles import SPACE_ROLES
from .catalog_value import label_or_none
from .member_value import member_epoch, member_space_id_or_none
from .principal_names import principal_or_none
from .wall_value import WALL_STATUSES, wall_intro_out, wall_task_out

#: Gateway caps company names at 128 and space names at 64;
#: the store bound only refuses unbounded/multiline names and
#: leaves room for the migration rename suffix.
SPACE_NAME_MAX = 256


def space_name_or_none(value: Any) -> Optional[str]:
    """Bounded single-line Space/company name, else None."""
    if isinstance(value, str):
        value = str.__str__(value)
    return label_or_none(value, SPACE_NAME_MAX)


def space_id_or_none(value: Any) -> Optional[str]:
    """Bounded single-token Space/company/legacy id, else None."""
    return member_space_id_or_none(value)


def space_epoch(value: Any) -> float:
    return member_epoch(value)


def _canonical_id(row: Dict[str, Any], key: str) -> Optional[str]:
    ident = space_id_or_none(row.get(key))
    if ident is None or ident != row.get(key):
        return None
    return ident


def _canonical_owner(row: Dict[str, Any]) -> Optional[str]:
    owner = principal_or_none(row.get("owner"))
    if owner is None or owner != row.get("owner"):
        return None
    return owner


def auth_space_row_out(row: Any) -> Optional[Dict[str, Any]]:
    """Clean one authoritative Space row, or None when it is
    not a canonical Space (garbage rows skipped fail-closed)."""
    if not isinstance(row, dict):
        return None
    space_id = _canonical_id(row, "space_id")
    company_id = _canonical_id(row, "company_id")
    name = space_name_or_none(row.get("name"))
    owner = _canonical_owner(row)
    if space_id is None or company_id is None or name is None \
            or owner is None:
        return None
    out: Dict[str, Any] = {
        "space_id": space_id,
        "company_id": company_id,
        "name": name,
        "owner": owner,
        "created_at": space_epoch(row.get("created_at")),
    }
    if "company_name" in row:
        company_name = space_name_or_none(row.get("company_name"))
        if company_name is None:
            return None
        out["company_name"] = company_name
    return out


def company_row_out(row: Any) -> Optional[Dict[str, Any]]:
    """Clean one company row, or None when not canonical."""
    if not isinstance(row, dict):
        return None
    company_id = _canonical_id(row, "company_id")
    name = space_name_or_none(row.get("name"))
    owner = _canonical_owner(row)
    if company_id is None or name is None or owner is None:
        return None
    out: Dict[str, Any] = {
        "company_id": company_id,
        "name": name,
        "owner": owner,
        "created_at": space_epoch(row.get("created_at")),
    }
    if "space_id" in row:
        space_id = _canonical_id(row, "space_id")
        if space_id is None:
            return None
        out["space_id"] = space_id
    if "space_name" in row:
        space_name = space_name_or_none(row.get("space_name"))
        if space_name is None:
            return None
        out["space_name"] = space_name
    return out


def legacy_map_row_out(row: Any) -> Optional[Dict[str, Any]]:
    if not isinstance(row, dict):
        return None
    legacy_id = _canonical_id(row, "legacy_space_id")
    space_id = _canonical_id(row, "space_id")
    company_id = _canonical_id(row, "company_id")
    if legacy_id is None or space_id is None or company_id is None:
        return None
    return {
        "legacy_space_id": legacy_id,
        "space_id": space_id,
        "company_id": company_id,
        "migrated_at": space_epoch(row.get("migrated_at")),
    }


def _count_or_zero(value: Any) -> int:
    return value if type(value) is int and value >= 0 else 0


def legacy_space_row_out(row: Any) -> Optional[Dict[str, Any]]:
    """Clean one legacy collaboration-Space row, or None."""
    if not isinstance(row, dict):
        return None
    space_id = _canonical_id(row, "space_id")
    name = space_name_or_none(row.get("name"))
    owner = _canonical_owner(row)
    if space_id is None or name is None or owner is None:
        return None
    out: Dict[str, Any] = {
        "space_id": space_id,
        "name": name,
        "intro": wall_intro_out(row.get("intro")),
        "owner": owner,
        "created_at": space_epoch(row.get("created_at")),
        "updated_at": space_epoch(row.get("updated_at")),
    }
    for key in ("member_count", "task_count"):
        if key in row:
            out[key] = _count_or_zero(row.get(key))
    return out


def legacy_member_row_out(row: Any) -> Optional[Dict[str, Any]]:
    if not isinstance(row, dict):
        return None
    space_id = _canonical_id(row, "space_id")
    principal = principal_or_none(row.get("principal"))
    role = row.get("role")
    if space_id is None or principal is None \
            or principal != row.get("principal") \
            or role not in SPACE_ROLES:
        return None
    return {
        "space_id": space_id,
        "principal": principal,
        "role": role,
        "joined_at": space_epoch(row.get("joined_at")),
    }


def legacy_task_row_out(row: Any) -> Optional[Dict[str, Any]]:
    """Clean one legacy wall-task row via the wall authority.

    Rows written by the old swapped-column add_task (status
    holds the assignee, assignee holds ``todo``) read back
    un-swapped when unambiguous; stored rows never rewritten.
    """
    if not isinstance(row, dict):
        return None
    space_id = _canonical_id(row, "space_id")
    if space_id is None:
        return None
    item = dict(row)
    if item.get("status") not in WALL_STATUSES \
            and item.get("assignee") in WALL_STATUSES:
        item["status"], item["assignee"] = \
            item["assignee"], item.get("status") or ""
    cleaned = wall_task_out(item, space_id=space_id, record_id="")
    if cleaned is None or not cleaned["item_id"]:
        return None
    cleaned.pop("_record_id", None)
    return cleaned
