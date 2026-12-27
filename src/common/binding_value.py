"""Pump binding shape judgement sole authority (binding-check).

The resident-pump binding (probation gate / governance gate /
orchestrator executor) read queue items and verdicts with ``str()``
and truthiness: a container ``bot_id`` became its repr (secret
included) as the employee lookup key, a container goal description
was executed as repr text, probation ``allowed=1/"yes"/"on"`` read
as allow, governance ``allowed="false"`` / a garbage verdict / a
control exception read as allow past the emergency-stop gate, and
non-dict items/verdicts/outcomes crashed the gate and executor.
Identity text delegates to ``agent_value``, goal text to
``goal_value``, slip ids to ``probation_value``; this module only
judges binding shapes.  Exact types only -- evil subclass hooks
never run -- and every gate face fails closed: only a true ``True``
allows, garbage defers, never str()-ified.
"""
from __future__ import annotations

from typing import Any, Dict, Optional, Tuple

from src.common.agent_value import agent_id_or_none, token_count_or_none
from src.common.goal_value import goal_text_or_none
from src.common.probation_value import slip_id_or_none
from src.common.profile_value import judge_single_line

MAX_REASON_CHARS = 512
MAX_RESULT_CHARS = 20000
#: One outstanding slip per Bot is cached; the cache itself is
#: bounded so garbage bot keys cannot grow it without limit.
MAX_PENDING_BOTS = 1024

_BOT_KEYS = ("bot_id", "assignee_id", "employee_name", "bot")
_GOAL_KEYS = ("description", "title", "goal")


def exact_dict_or_none(value: Any) -> Optional[Dict[str, Any]]:
    """Plain dict only; subclass ``get`` hooks never run."""
    return value if type(value) is dict else None


def _exact_text(value: Any) -> Optional[str]:
    return value if type(value) is str else None


def judged_id_or_none(value: Any) -> Optional[str]:
    """Bounded single-line id (agent_value authority), exact str."""
    text = _exact_text(value)
    return agent_id_or_none(text) if text is not None else None


def reason_or_empty(value: Any) -> str:
    """Judged single-line reason, else empty (never riding)."""
    text = _exact_text(value)
    if text is None:
        return ""
    return judge_single_line(text, MAX_REASON_CHARS) or ""


def slip_or_none(value: Any) -> Optional[str]:
    """Approval slip id (probation_value authority), exact str."""
    text = _exact_text(value)
    return slip_id_or_none(text) if text is not None else None


def _first_present(item: Dict[str, Any], keys: Tuple[str, ...]):
    """(present, value): first key that is neither absent nor empty.

    A present-but-garbage value is returned as-is for the caller to
    refuse -- it never falls through to a later key, so a container
    ``bot_id`` cannot be masked by a valid ``assignee_id``.
    """
    for key in keys:
        value = item.get(key)
        if value is None:
            continue
        if type(value) is str and not value.strip():
            continue
        return True, value
    return False, None


def bot_key_state(item: Any) -> Tuple[str, Optional[str]]:
    """("named", key) / ("unnamed", None) / ("invalid", None)."""
    judged = exact_dict_or_none(item)
    if judged is None:
        return "invalid", None
    present, value = _first_present(judged, _BOT_KEYS)
    if not present:
        return "unnamed", None
    key = judged_id_or_none(value)
    return ("named", key) if key else ("invalid", None)


def gate_verdict_or_none(value: Any) -> Optional[Dict[str, Any]]:
    """Probation/inner gate verdict, judged; None when garbage.

    Only a true ``True`` allows -- ``1``/``"yes"``/``"on"`` are
    garbage, not consent.  Reason/approval_id are judged, mutated
    only on true ``True``.
    """
    verdict = exact_dict_or_none(value)
    if verdict is None:
        return None
    allowed = verdict.get("allowed", verdict.get("allow"))
    if allowed is not True and allowed is not False:
        return None
    return {
        "allow": allowed,
        "reason": reason_or_empty(verdict.get("reason")),
        "approval_id": slip_or_none(verdict.get("approval_id")),
        "mutated": verdict.get("mutated") is True,
    }


def governance_block_or_none(value: Any) -> Optional[Dict[str, Any]]:
    """Governance verdict -> judged block summary, or None = allowed.

    Only ``allowed is True`` passes; ``allowed is False`` blocks
    with a judged ``blocked_by``; anything else (``"false"``, ``1``,
    non-dict) is garbage and blocks as unavailable -- the estop
    gate never fails open on a shape it cannot read.
    """
    verdict = exact_dict_or_none(value)
    if verdict is None:
        return {"allowed": False, "blocked_by": "unavailable",
                "reason": ""}
    if verdict.get("allowed") is True:
        return None
    if verdict.get("allowed") is False:
        blocked_by = judged_id_or_none(verdict.get("blocked_by"))
        return {"allowed": False,
                "blocked_by": blocked_by or "paused",
                "reason": reason_or_empty(verdict.get("reason"))}
    return {"allowed": False, "blocked_by": "unavailable", "reason": ""}


def executor_item_or_none(item: Any) -> Optional[Dict[str, str]]:
    """Judged executor inputs, or None (caller reports failed).

    Goal text is bounded goal_value text; a container description
    is refused, never executed as repr.  Bot/owner ids are judged
    ids; absent reads empty, garbage refuses the item.
    """
    judged = exact_dict_or_none(item)
    if judged is None:
        return None
    present, raw_goal = _first_present(judged, _GOAL_KEYS)
    if not present or type(raw_goal) is not str:
        return None
    goal = goal_text_or_none(raw_goal.strip())
    if not goal:
        return None
    present, raw_bot = _first_present(
        judged, ("bot_id", "assignee_id"))
    bot_id = judged_id_or_none(raw_bot) if present else ""
    if present and not bot_id:
        return None
    present, raw_owner = _first_present(judged, ("owner_account_id",))
    owner = judged_id_or_none(raw_owner) if present else ""
    if present and not owner:
        return None
    present, raw_goal_id = _first_present(judged, ("goal_id", "id"))
    goal_id = judged_id_or_none(raw_goal_id) if present else ""
    return {"goal_text": goal, "bot_id": bot_id or "",
            "owner_account_id": owner or "", "goal_id": goal_id or ""}


def executor_out_or_none(out: Any, route: Any) -> Dict[str, Any]:
    """Judged executor outcome; garbage reads failed, never crashes."""
    judged_route = reason_or_empty(route)
    verdict = exact_dict_or_none(out)
    if verdict is None:
        return {"status": "failed", "output": "",
                "error": "executor outcome invalid",
                "route": judged_route, "goal_id": None,
                "usage": {"total_tokens": 0, "tokens_in": 0,
                          "tokens_out": 0, "calls": 0}}
    completed = verdict.get("status") == "completed" \
        and type(verdict.get("status")) is str
    text = _exact_text(verdict.get("result_text"))
    result_text = goal_text_or_none(text, MAX_RESULT_CHARS) \
        if text is not None else None
    aggregate = exact_dict_or_none(verdict.get("aggregate")) or {}
    usage_total = exact_dict_or_none(aggregate.get("usage_total")) or {}
    return {
        "status": "completed" if completed else "failed",
        "output": result_text or "",
        "error": None if completed else (result_text or ""),
        "route": judged_route,
        "goal_id": judged_id_or_none(verdict.get("goal_id")),
        "usage": {
            "total_tokens": token_count_or_none(
                verdict.get("tokens_used")) or 0,
            "tokens_in": token_count_or_none(
                usage_total.get("tokens_in")) or 0,
            "tokens_out": token_count_or_none(
                usage_total.get("tokens_out")) or 0,
            "calls": token_count_or_none(usage_total.get("calls")) or 0,
        },
    }
