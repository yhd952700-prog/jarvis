"""Bot registration/roster shape judgement sole authority (bot-check).

Pilot-bot registration and the builtin-employee roster/resolver read
caller/mutated shapes: a container bot name or role rode verbatim
into the employee store, a non-dict or partial spec crashed with
``TypeError``/``KeyError``, ``enable_observability="false"`` read
truthy, a bare-string capability list and a bare-string created-name
list character-split, a container owner was ``str()``-ified (repr
identity, secret riding into the store), garbage roster rows crashed
the whole roster (``agents="abc"`` -> ``'str' object has no
attribute 'keys'``), and a non-callable shared executor produced a
resolver that only failed at dispatch time.  Name/count/entry
judgement delegates to ``agent_value``; this module only judges bot
shapes.  Write faces refuse (``None`` -> caller raises before any
write), read faces skip garbage rows -- never str()-ified, never
character-split.
"""
from __future__ import annotations

from typing import Any, Dict, List, Optional

from src.common.agent_value import (
    agent_count_judged,
    bounded_text,
    employee_name_or_none,
    entries_or_empty,
)

MAX_ROLE_CHARS = 2000
MAX_OWNER_CHARS = 256
SPEC_KEYS = ("name", "role_description", "agent_count", "agent_types",
             "enable_observability", "default_capabilities")


def bot_name_or_none(value: Any) -> Optional[str]:
    return employee_name_or_none(value)


def role_or_none(value: Any) -> Optional[str]:
    if not isinstance(value, str):
        return None
    return value[:MAX_ROLE_CHARS]


def owner_judged(value: Any) -> str:
    """Owner account id: bounded text or ``""`` (unbound).

    A container/bool owner used to ``str()`` into a repr identity.
    """
    if not isinstance(value, str):
        return ""
    return value.strip()[:MAX_OWNER_CHARS]


def spec_or_none(value: Any) -> Optional[Dict[str, Any]]:
    """Judged pilot-bot spec, or None (caller refuses, zero writes).

    All six keys must be present; name must judge, role must be
    text.  Count/entries delegate to ``agent_value`` (bare string is
    ONE entry); observability only a real bool counts, garbage reads
    False (the pilot default) -- ``"false"`` never enables it.
    """
    if not isinstance(value, dict):
        return None
    if any(key not in value for key in SPEC_KEYS):
        return None
    name = bot_name_or_none(value.get("name"))
    role = role_or_none(value.get("role_description"))
    if name is None or role is None:
        return None
    count = value.get("agent_count")
    return {
        "name": name,
        "role_description": role,
        "agent_count": agent_count_judged(count) if type(count) is int else 1,
        "agent_types": entries_or_empty(value.get("agent_types")) or ["general"],
        "enable_observability": value.get("enable_observability") is True,
        "default_capabilities": entries_or_empty(
            value.get("default_capabilities")),
    }


def created_names(value: Any) -> List[str]:
    """Newly-created role names: judged text entries only.

    A bare string is garbage here (not one name, never its
    characters); containers/numbers are dropped.
    """
    if not isinstance(value, (list, tuple)):
        return []
    out: List[str] = []
    for item in value[:256]:
        name = bot_name_or_none(item)
        if name and name not in out:
            out.append(name)
    return out


def employee_rows(value: Any) -> List[Any]:
    """Employee sequence: list/tuple only; a bare string is garbage."""
    if isinstance(value, (list, tuple)):
        return list(value)
    return []


def agent_ids_of(employee: Any) -> List[str]:
    """Judged agent ids from an employee's agents mapping."""
    agents = getattr(employee, "agents", None)
    if not isinstance(agents, dict):
        return []
    out: List[str] = []
    for key in list(agents.keys())[:256]:
        judged = bot_name_or_none(key)
        if judged and judged not in out:
            out.append(judged)
    return out


def roster_row(employee: Any) -> Optional[Dict[str, Any]]:
    """One roster row, or None for a garbage employee row."""
    name = bot_name_or_none(getattr(employee, "name", None))
    if name is None:
        return None
    return {
        "name": name,
        "role": bounded_text(getattr(employee, "role_description", ""), MAX_ROLE_CHARS),
        "capabilities": entries_or_empty(
            getattr(employee, "default_capabilities", [])),
        "agent_ids": agent_ids_of(employee),
    }
