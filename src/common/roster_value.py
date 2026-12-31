"""Roster shape judgement sole authority (roster-check 2026-12-27).

Residual faces: gateway roster account filter, ai roster_payload
adapter (registry rows, provider honesty, real employees), dual
roster_payload contract, employee_store list_summaries. Garbage rows
crashed the whole roster, container name/owner/model str()-ified
into repr identity with secret riding to the frontend, garbage
counts crashed int(), dual unwrap crashed / echoed container
error shapes. Read faces skip/clean garbage, never str()-ify,
never character-split; contract faces refuse neutrally.
"""

from __future__ import annotations
from typing import Any, Dict, List, Optional

MAX_TEXT = 512
MAX_COUNT = 10_000_000


def judged_text(value: Any, limit: int = MAX_TEXT) -> Optional[str]:
    if type(limit) is not int:
        return None
    if not isinstance(value, str):
        return None
    # Control chars (incl. newlines) collapse to spaces: a roster name
    # must never break lines / inject fake roster entries downstream.
    text = " ".join(
        "".join(ch if ord(ch) >= 32 and ord(ch) != 127 else " " for ch in value).split()
    )
    return text[:limit] if text else None


def text_or_empty(value: Any, limit: int = MAX_TEXT) -> str:
    if type(limit) is not int:
        return ""
    return judged_text(value, limit) or ""


def judged_count(value: Any) -> int:
    from src.common.policy_value import clamped_int
    return clamped_int(value, 0, 0, MAX_COUNT)


def clean_agent_rows(value: Any) -> List[Dict[str, Any]]:
    if type(value) not in (list, tuple):
        return []
    rows = []
    seen = set()
    for agent in value:
        if type(agent) is not dict:
            continue
        agent_id = judged_text(agent.get("id"))
        if agent_id is None or agent_id in seen:
            continue
        seen.add(agent_id)
        rows.append(
            {
                "id": judged_text(agent.get("id")),
                "agent_type": judged_text(agent.get("agent_type")),
                "status": judged_text(agent.get("status")),
            }
        )
    return rows


def clean_employee_rows(value: Any) -> List[Dict[str, Any]]:
    if type(value) not in (list, tuple):
        return []
    rows = []
    seen_names = set()
    for row in value:
        if type(row) is not dict:
            continue
        name = judged_text(row.get("name")) or judged_text(row.get("id"))
        if not name or name in seen_names:
            continue
        seen_names.add(name)
        agents = clean_agent_rows(row.get("agents"))
        emp_id = text_or_empty(row.get("employee_id") or row.get("agent_id"))
        rows.append(
            {
                "id": name,
                "name": name,
                "employee_id": emp_id,
                "agent_id": emp_id,
                "role_description": text_or_empty(row.get("role_description"), 2000),
                "owner_account_id": text_or_empty(row.get("owner_account_id"), 256),
                "model": judged_text(row.get("model")),
                # Count must match the agents actually shown; a stored
                # count claiming 999 with no agents is a fake roster.
                "agent_count": len(agents) if "agents" in row else judged_count(row.get("agent_count")),
                "agents": agents,
                "total_tasks_submitted": judged_count(row.get("total_tasks_submitted")),
                "total_tasks_completed": judged_count(row.get("total_tasks_completed")),
                "total_tasks_failed": judged_count(row.get("total_tasks_failed")),
            }
        )
    return rows


def clean_registry_row(row: Any, keys) -> Optional[Dict[str, Any]]:
    if type(row) is not dict or type(keys) not in (
            tuple, list, set, frozenset, dict):
        return None
    from src.common.policy_value import exact_str_items
    return {k: judged_text(row.get(k)) if k != "test_count"
            else judged_count(row.get(k))
            for k in exact_str_items(keys)}
