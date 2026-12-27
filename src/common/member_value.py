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

Member residual (member-check 2026-12-27): the squad members
(``src/team/store.py``), the gateway member projection, and the
ai team_store members judged almost nothing -- container
kind/name/model/agent ``str()``-rode into storage (secret repr
included), a container owner/id crashed sqlite binding,
``active="false"`` read enabled on write and in the projection,
huge names were stored unbounded, and legacy garbage rows
(blob name, ``active=2``/``"false"``, inf/text epochs, unknown
ai role/status) rode back raw.  Text/flag/base-url judgement
delegates to ``catalog_value``; garbage writes are refused
without echo, garbage reads are a clean miss, legacy garbage
rows are skipped (never rewritten).

Member residual d (member-check-d 2026-12-27): the dual-engine
member policy contract and its company_space adapter judged no
shapes -- a container space str()-rode (secret repr) into the
sidecar IPC envelope, huge space/existing_role rode unbounded,
unhashable method / bare-string params / non-mapping response
or sidecar outcome crashed, secret-named params rode into the
request, container error reprs and transport/sidecar exception
text echoed, and a container existing_role read None (bypassing
the existing-owner guard).  Contract shapes delegate to
``failure_value``; member authorization keeps no global_legacy
bucket -- garbage space refuses before IPC, garbage
existing_role refuses fail-closed, never None.

Member residual e (member-check-e 2026-12-27): the gateway
space_guard member gates judged no shapes -- is_root="false"/1
read root on every gate, container space/principal/agent
str()-rode as repr lookup keys, a garbage agent id read
unbound, bare-string/dict goal assignees and dict tasks hid
space-bound assignments, garbage group refs crashed, one
garbage membership row killed the visible-space list, a
missing is_root read unlimited scope, and a garbage principal
read root in a zero-account tree.  Only real True is root;
present-but-garbage ids/names/collections fail closed, while
genuinely unset (empty/None) keeps the legacy owner rule.
"""

from __future__ import annotations

import math
from typing import Any, Dict, Optional, Tuple

from ..company_space.roles import SPACE_ROLES, parse_space_role
from .catalog_value import base_url_or_none, flag_or_none, label_or_none
from .principal_names import principal_or_none
from .record_value import record_id_or_none

#: Same epoch ceiling as the other *_value authorities (2100-01-01).
MEMBER_EPOCH_MAX = 4102444800.0


def member_space_id_or_none(value: Any) -> Optional[str]:
    """Bounded single-token space id, or None (empty is invalid)."""
    if isinstance(value, str):
        value = str.__str__(value)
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
    out = {
        "space_id": space_id,
        "principal_id": principal,
        "role": role,
        "created_at": member_epoch(row.get("created_at")),
    }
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


# --- squad / ai-team member residual shapes (member-check 20261227) ---

MEMBER_KIND_MAX = 64
MEMBER_NAME_MAX = 128
MEMBER_OWNER_MAX = 256
MEMBER_MODEL_ID_MAX = 128
MEMBER_AGENT_ID_MAX = 256
MEMBER_FAILURES_MAX = 1000000
TEAM_MEMBER_STATUSES = ("idle", "running", "failed")


def member_text_or_none(value: Any, cap: int) -> Optional[str]:
    """Bounded single-line member text, else None (no str() ride)."""
    if isinstance(value, str):
        value = str.__str__(value)
    return label_or_none(value, cap)


def member_owner_or_none(value: Any) -> Optional[str]:
    return label_or_none(value, MEMBER_OWNER_MAX)


def member_id_or_none(value: Any) -> Optional[str]:
    return label_or_none(value, MEMBER_AGENT_ID_MAX)


def member_flag_or_none(value: Any) -> Optional[bool]:
    """Active/escalated flag: only real True/False/1/0 judge."""
    return flag_or_none(value)


def member_optional_text(value: Any, cap: int) -> Optional[str]:
    """Optional member text: unset/empty reads "", garbage None."""
    if value is None:
        return ""
    if isinstance(value, str) and not value.strip():
        return ""
    return label_or_none(value, cap)


def member_model_id_or_none(value: Any) -> Optional[str]:
    """Optional model id: unset reads None, garbage reads False-y
    sentinel via ``member_model_id_judged``; here None = unset."""
    if value is None or (isinstance(value, str) and not value.strip()):
        return None
    return label_or_none(value, MEMBER_MODEL_ID_MAX)


def squad_member_row_out(row: Any) -> Optional[Dict[str, Any]]:
    """Clean one stored squad-member row, or None when it is not a
    judged member (legacy garbage rows skipped fail-closed)."""
    if not isinstance(row, dict):
        return None
    member_id = member_id_or_none(row.get("member_id"))
    owner = member_owner_or_none(row.get("owner"))
    kind = member_text_or_none(row.get("kind"), MEMBER_KIND_MAX)
    name = member_text_or_none(row.get("name"), MEMBER_NAME_MAX)
    agent_id = member_optional_text(row.get("agent_id"), MEMBER_AGENT_ID_MAX)
    active = flag_or_none(row.get("active"))
    if (
        member_id is None
        or owner is None
        or kind is None
        or name is None
        or agent_id is None
        or active is None
    ):
        return None
    raw_model = row.get("model_id")
    if raw_model is not None and not (isinstance(raw_model, str) and not raw_model.strip()):
        model_id = member_model_id_or_none(raw_model)
        if model_id is None:
            return None
    else:
        model_id = None
    return {
        "member_id": member_id,
        "owner": owner,
        "kind": kind,
        "name": name,
        "agent_id": agent_id,
        "model_id": model_id,
        "active": 1 if active else 0,
        "created_at": member_epoch(row.get("created_at")),
        "updated_at": member_epoch(row.get("updated_at")),
    }


def public_member_out(member: Any) -> Dict[str, Any]:
    """Gateway member projection: judged fields only, never repr."""
    row = member if isinstance(member, dict) else {}
    active = flag_or_none(row.get("active"))
    return {
        "member_id": member_id_or_none(row.get("member_id")) or "",
        "kind": member_text_or_none(row.get("kind"), MEMBER_KIND_MAX) or "",
        "name": member_text_or_none(row.get("name"), MEMBER_NAME_MAX) or "",
        "model_id": member_model_id_or_none(row.get("model_id")),
        "active": bool(active),
        "created_at": member_epoch(row.get("created_at")),
        "updated_at": member_epoch(row.get("updated_at")),
    }


def team_member_row_out(row: Any, roles: Tuple[str, ...]) -> Optional[Dict[str, Any]]:
    """Clean one stored ai-team member row, or None for a row whose
    role is not a team role.  Garbage status/failures/escalated/
    epochs/model fields read safe defaults, never raw."""
    if not isinstance(row, dict):
        return None
    role = row.get("role")
    if role not in roles:
        return None
    status = row.get("status")
    failures = row.get("consecutive_failures")
    if type(failures) is not int or failures < 0:
        failures = 0
    base_url = base_url_or_none(row.get("model_base_url"))
    return {
        "role": role,
        "agent_id": member_optional_text(row.get("agent_id"), MEMBER_AGENT_ID_MAX) or "",
        "display_name": member_text_or_none(row.get("display_name"), MEMBER_NAME_MAX) or "",
        "status": status if status in TEAM_MEMBER_STATUSES else "idle",
        "consecutive_failures": min(failures, MEMBER_FAILURES_MAX),
        "escalated": flag_or_none(row.get("escalated")) is True,
        "updated_at": member_epoch(row.get("updated_at")),
        "model_config_id": member_optional_text(row.get("model_config_id"), MEMBER_MODEL_ID_MAX)
        or "",
        "model_provider": member_optional_text(row.get("model_provider"), MEMBER_KIND_MAX) or "",
        "model_name": member_optional_text(row.get("model_name"), MEMBER_NAME_MAX) or "",
        "model_base_url": base_url or "",
    }


# --- dual-engine member policy contract shapes (member-check-d) --

def judged_member_space(value: Any) -> Optional[str]:
    """Real Space for member authorization, else None.

    No global_legacy bucket here: garbage reads None and the
    caller refuses before IPC (never a repr space)."""
    return member_space_id_or_none(value)


def judged_member_method(value: Any, methods: Any) -> Optional[str]:
    from .failure_value import failure_method_or_none
    return failure_method_or_none(value, methods)


def judged_member_params(value: Any) -> Optional[Dict[str, Any]]:
    """Real mapping params, secret-named keys dropped; else None."""
    from .failure_value import failure_params_or_none
    return failure_params_or_none(value)


def member_error_parts(error: Any) -> Dict[str, Any]:
    """Judged error envelope parts; garbage reads neutral defaults."""
    from .failure_value import failure_error_parts
    parts = failure_error_parts(error)
    if parts["message"] == "model failure core refused":
        parts["message"] = "member policy core refused"
    return parts


# --- space_guard member-gate shapes (member-check-e) ---

MEMBER_GATE_ROWS_MAX = 1000


def member_root_flag(value: Any) -> bool:
    """Root flag: only real True is root ("false"/1 never)."""
    return value is True


def _member_exact_text(value: Any) -> Optional[str]:
    if not isinstance(value, str):
        return None
    return str.__str__(value)


def member_gate_space(value: Any) -> Optional[str]:
    """Gate space id: "" unset (legacy), None garbage, else id."""
    if value is None:
        return ""
    text = _member_exact_text(value)
    if text is None:
        return None
    if not text.strip():
        return ""
    return member_space_id_or_none(text)


def member_gate_id(value: Any) -> Optional[str]:
    """Gate agent/group id: "" unset, None garbage, else id."""
    if value is None:
        return ""
    text = _member_exact_text(value)
    if text is None:
        return None
    if not text.strip():
        return ""
    judged = label_or_none(text, MEMBER_AGENT_ID_MAX)
    if judged is None or any(ch.isspace() for ch in judged):
        return None
    return judged


def member_gate_name(value: Any) -> Optional[str]:
    """Gate employee name: "" unset, None garbage, else name."""
    if value is None:
        return ""
    text = _member_exact_text(value)
    if text is None:
        return None
    if not text.strip():
        return ""
    return label_or_none(text, MEMBER_NAME_MAX)


def member_gate_rows(value: Any) -> Optional[list]:
    """Gate row collection: [] unset, None garbage, else dict rows.

    Bare string/dict/scalar, non-dict rows and over-cap
    collections are garbage (None): a hidden assignment must
    never read as unassigned.  Evil subclass hooks never run.
    """
    if value is None:
        return []
    if type(value) is list:
        items = list.__getitem__(value, slice(MEMBER_GATE_ROWS_MAX + 1))
    elif type(value) is tuple:
        items = list(tuple.__getitem__(value, slice(MEMBER_GATE_ROWS_MAX + 1)))
    else:
        return None
    if len(items) > MEMBER_GATE_ROWS_MAX:
        return None
    if any(type(row) is not dict for row in items):
        return None
    return items


def member_gate_names(value: Any) -> Optional[list]:
    """Gate name collection: [] unset, bare string is ONE name,
    None garbage (dict/scalar/over-cap), else the raw entries."""
    if value is None:
        return []
    if isinstance(value, str):
        return [value]
    if type(value) is list:
        items = list.__getitem__(value, slice(MEMBER_GATE_ROWS_MAX + 1))
    elif type(value) is tuple:
        items = list(tuple.__getitem__(value, slice(MEMBER_GATE_ROWS_MAX + 1)))
    elif type(value) is set:
        items = list(value)[:MEMBER_GATE_ROWS_MAX + 1]
    else:
        return None
    if len(items) > MEMBER_GATE_ROWS_MAX:
        return None
    return items
