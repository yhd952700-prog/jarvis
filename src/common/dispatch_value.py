"""派活形状判定唯一权威（dispatch-check 20261226）。

派活队列（a2a DispatchQueue）与 Paperclip 派单
（TaskDispatchStore）的声明字段来自调用方/盘上可改坏的
输入：容器 id 绝不 str() repr 落盘或 unhashable 崩队列，
NaN/inf/字符串时刻绝不进排序/落库，``"false"`` 绝不真值
读成 force_fresh，垃圾审批状态绝不读成已批准，敏感键
绝不随任务进溢出落盘。通用判定委托 delegate_value /
memory_value，不另立副本。
"""
from __future__ import annotations

import time
from typing import Any, Dict, List, Optional

from src.common.delegate_value import (
    judged_approval_required, judged_delegate_id, judged_timestamp)
from src.common.memory_value import clean_context

__all__ = [
    "clean_dispatch_item", "clean_overflow", "dispatch_error_parts",
    "judged_approval_state", "judged_cap", "judged_dispatch_count",
    "judged_dispatch_flag", "judged_dispatch_id",
    "judged_dispatch_method", "judged_dispatch_params",
    "judged_dispatch_space", "judged_dispatch_status_code",
    "judged_dispatch_text", "judged_now", "judged_view_text", "judged_dispatch_member",
    "clean_dispatch_spec", "judged_data_level",
    "clean_dispatch_verdict", "clean_dispatch_kwargs",
    "dispatch_last_message", "dispatch_task_facts",
    "dispatch_wake_id", "dispatch_claim_result",
    "dispatch_settle_facts",
]


def judged_dispatch_id(value: Any) -> str:
    return judged_delegate_id(value)


def judged_dispatch_text(value: Any, cap: int = 2000) -> str:
    # Exact text only: str-subclass hooks must never run (dispatch-d).
    if type(value) is not str:
        return ""
    if type(cap) is not int or cap < 0:
        cap = 2000
    return value.strip()[:cap]


def judged_cap(value: Any, default: int, high: int = 100000) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        return default
    return min(high, max(0, value))


def judged_now(value: Any) -> float:
    ts = judged_timestamp(value)
    return ts if ts is not None else time.time()


def judged_dispatch_flag(value: Any) -> bool:
    return judged_approval_required(value)


def judged_approval_state(value: Any) -> Optional[str]:
    """审批状态须为文本；容器/垃圾读 None（绝不读成已批准）。"""
    if type(value) is not str:
        return None
    return value.strip().lower()[:64]


def clean_dispatch_item(task: Any) -> Dict[str, Any]:
    """任务条目清洗：非 dict 显性拒绝，敏感键递归剥离。"""
    if type(task) is not dict:
        raise ValueError("dispatch task must be a dict")
    return clean_context(task)


def clean_overflow(value: Any) -> List[Dict[str, Any]]:
    """溢出区读面清洗：只认带判定 id 的 dict 条目。"""
    if type(value) is not list:
        return []
    out: List[Dict[str, Any]] = []
    for item in value:
        if type(item) is not dict:
            continue
        item_id = judged_dispatch_id(item.get("id"))
        if not item_id:
            continue
        cleaned = clean_context(item)
        cleaned["id"] = item_id
        out.append(cleaned)
    return out


# ── dispatch-check-b 20261227: governance contract + views ──
# Residual faces: governance dispatch envelope/build/unwrap/
# transport echoed container reprs (secrets included), crashed
# on unhashable method / bare params / non-mapping response or
# sidecar outcome, and DispatchError + wake/claim views rode
# tampered rows straight out (int() crash on garbage counts).
# Judgement delegates to failure_value; no second copy.

def judged_dispatch_space(value: Any) -> Optional[str]:
    from src.common.failure_value import failure_space_or_none
    return failure_space_or_none(value)


def judged_dispatch_method(value: Any, methods: Any) -> Optional[str]:
    from src.common.failure_value import failure_method_or_none
    return failure_method_or_none(value, methods)


def judged_dispatch_params(value: Any) -> Optional[Dict[str, Any]]:
    from src.common.failure_value import failure_params_or_none
    return failure_params_or_none(value)


def dispatch_error_parts(error: Any) -> Dict[str, Any]:
    from src.common.failure_value import failure_error_parts
    parts = failure_error_parts(error)
    if parts["message"] == "model failure core refused":
        parts["message"] = "governance dispatch core refused"
    return parts


def judged_dispatch_count(value: Any) -> int:
    """Tampered-row count: real int only, clamped, else 0."""
    if isinstance(value, bool) or not isinstance(value, int):
        return 0
    return min(1000000000, max(0, value))


def judged_dispatch_status_code(value: Any) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        return 500
    return value if 100 <= value <= 599 else 500


def judged_view_text(value: Any, cap: int = 2000) -> Optional[str]:
    """Stock-row text for views: bounded real text, garbage None.

    A repr-looking stock string (``{'api_key': ...}``) is a
    tampered row, never echoed to the frontend.
    """
    if value is None:
        return None
    text = judged_dispatch_text(value, cap)
    if not text or text[0] in "{[":
        return None
    return text


# ── dispatch-check-c 20261227: orchestration/governance/integrators ──
# Residual faces: pool hidden="false" bypassed cross-Space gate,
# container space repr (secret) rode error text, non-dict members
# crashed, preassigned specs repr'd container id/description and
# split bare-string depends_on, junk task metadata crashed
# register, classify level crossed IPC unbounded and verdict
# extras rode back, AutoGen/AG2 echoed api_key + container prompts.

def judged_dispatch_member(value: Any) -> Optional[Dict[str, Any]]:
    """Pool member: mapping only; id/space judged, hidden true-only."""
    if type(value) is not dict:
        return None
    member = clean_context(value)
    member["id"] = judged_dispatch_id(value.get("id"))
    member["space_id"] = judged_dispatch_id(value.get("space_id"))
    member["hidden"] = value.get("hidden") is True
    name = judged_dispatch_text(value.get("name"), 200)
    if name:
        member["name"] = name
    elif "name" in member:
        member.pop("name", None)
    return member


def clean_dispatch_spec(value: Any) -> Optional[Dict[str, Any]]:
    """Preassigned spec: judged id/text/depends/metadata or None."""
    if type(value) is not dict:
        return None
    spec_id = judged_dispatch_id(value.get("id"))
    if not spec_id:
        return None
    raw_meta = value.get("metadata")
    metadata = clean_context(raw_meta) if type(raw_meta) is dict else {}
    depends: List[str] = []
    raw_depends = value.get("depends_on")
    if type(raw_depends) in (list, tuple):
        for item in raw_depends:
            dep = judged_dispatch_id(item)
            if dep and dep not in depends:
                depends.append(dep)
    return {
        "id": spec_id,
        "description": judged_dispatch_text(value.get("description"), 4000),
        "task_type": judged_dispatch_text(value.get("task_type"), 64)
        or "general",
        "bot_id": judged_dispatch_id(value.get("bot_id")),
        "depends_on": depends,
        "metadata": metadata,
    }


_DATA_LEVELS = ("public", "internal", "sensitive")


def judged_data_level(value: Any) -> Optional[str]:
    """Data level crossing IPC: known token or None (core: internal)."""
    if type(value) is not str:
        return None
    level = value.strip().lower()[:64]
    return level if level in _DATA_LEVELS else None


def clean_dispatch_verdict(value: Any) -> Optional[Dict[str, Any]]:
    """Classify verdict: known fields only, flags real bool or None."""
    if type(value) is not dict:
        return None
    level = judged_data_level(value.get("level"))
    channel = judged_dispatch_text(value.get("channel"), 64)
    policy = judged_dispatch_text(value.get("model_policy"), 64)
    cloud = value.get("cloud_fallback")
    creds = value.get("credentials_in_context")
    if (level is None or not channel or not policy
            or not isinstance(cloud, bool)
            or not isinstance(creds, bool)):
        return None
    return {
        "level": level,
        "channel": channel,
        "model_policy": policy,
        "cloud_fallback": cloud,
        "credentials_in_context": creds,
    }


def clean_dispatch_kwargs(value: Any) -> Dict[str, Any]:
    """Generate kwargs: mapping only, sensitive keys stripped."""
    if type(value) is not dict:
        return {}
    return clean_context(value)


def dispatch_last_message(value: Any) -> str:
    """Last chat message text: judged text or empty, never repr."""
    if type(value) not in (list, tuple) or not value:
        return ""
    last = value[-1]
    if type(last) is dict:
        return judged_dispatch_text(last.get("content"), 32000)
    return judged_dispatch_text(last, 32000)


# ── dispatch-check-d 20261227: goal/tasks dispatch faces ──
# Residual faces: tampered ledger task/assignee repr'd container
# space/agent (secret) into the dispatch store, crashed on
# non-dict task/assignee, human_hold="false" read as a hold,
# garbage settle entry crashed before settle (claim stayed live
# forever), container settle error repr'd secret, and evil
# str/dict subclass hooks crashed the judges above.

def dispatch_task_facts(task: Any) -> Dict[str, Any]:
    """Ledger task -> judged space/agent/human_hold (true-only)."""
    if type(task) is not dict:
        return {"space_id": "", "agent_id": "", "human_hold": False,
                "present": False}
    assignee = task.get("assignee")
    agent_id = (judged_dispatch_id(assignee.get("id"))
                if type(assignee) is dict else "")
    return {
        "space_id": judged_dispatch_id(task.get("space_id")),
        "agent_id": agent_id,
        "human_hold": task.get("human_hold") is True,
        "present": True,
    }


def dispatch_wake_id(value: Any) -> str:
    """Wake result -> judged wake_id or empty (never crash/repr)."""
    if type(value) is not dict:
        return ""
    return judged_dispatch_id(value.get("wake_id"))


def dispatch_claim_result(value: Any) -> Dict[str, Any]:
    """Claim result -> judged claimed/run_id/reason, fail-closed.

    Garbage or claimed-without-run-id reads not-claimed with a
    neutral reason: the caller must not run on an unknown claim
    (double-run) nor crash indexing a tampered result.
    """
    if type(value) is not dict:
        return {"claimed": False, "run_id": "",
                "reason": "dispatch_claim_unknown"}
    claim = value.get("claim")
    run_id = (judged_dispatch_id(claim.get("run_id"))
              if type(claim) is dict else "")
    if value.get("claimed") is True and run_id:
        return {"claimed": True, "run_id": run_id, "reason": ""}
    reason = judged_dispatch_text(value.get("reason"), 128)
    return {"claimed": False, "run_id": "",
            "reason": reason or "dispatch_claim_unknown"}


_TERMINAL_STATES = ("completed", "failed", "cancelled", "interrupted")


def dispatch_settle_facts(entry: Any, error: Any = "") -> Optional[Dict[str, Any]]:
    """Settle facts or None to keep the live claim.

    Only an exact-text non-terminal state keeps the claim live
    (still running; watchdog reclaims on lease expiry). Garbage
    entry/state settles failed -- a crashed settle left the claim
    live forever and blocked every redispatch. Error text is
    judged, never a container repr.
    """
    if type(entry) is dict:
        state = entry.get("state")
        if type(state) is str and state and state not in _TERMINAL_STATES:
            return None
        outcome = "completed" if state == "completed" else "failed"
        entry_error = entry.get("error")
    else:
        outcome, entry_error = "failed", None
    text = judged_dispatch_text(error, 2000) or judged_dispatch_text(
        entry_error, 2000)
    if not text and outcome != "completed":
        text = "goal run failed"
    return {"outcome": outcome, "error": text}
