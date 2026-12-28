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

import re
import time
import unicodedata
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


# ── dispatch-check-e 20261227: shadow/invisible/consistency ──
# Residual faces: shadow sensitive level downgraded to internal,
# shadow completed never settled (claim live forever), shadow
# human_hold/hidden keys bypassed hold/cross-Space gate, split
# secret / noncharacter / filler / pure-punct text rode dispatch
# faces, shadow duplicate overflow rows, evil int hooks, and
# depends/overflow scans were unbounded O(n^2).  Shadow fold
# delegates to principal_names, secret shape to session_value.

def _shadow_fields(value: Any, known) -> Optional[Dict[str, Any]]:
    """Known fields by exact or shadow spelling; conflicts garbage."""
    if type(value) is not dict:
        return None
    from src.common.principal_names import shadow_fold_text
    folds = {shadow_fold_text(k): k for k in known}
    out: Dict[str, Any] = {}
    for key, item in value.items():
        if type(key) is not str:
            # Evil/non-str key hooks must never run; exact-str
            # duplicate of a known field is a conflict, handled
            # by the name-in-out check below for str subclasses
            # via their exact copy.
            if not isinstance(key, str):
                continue
            key = str.__str__(key)
        if len(key) > 4096:
            return None
        name = key if key in known else folds.get(shadow_fold_text(key))
        if name is None:
            continue
        if name in out:
            return None
        out[name] = item
    return out


def _split_secret(text: str) -> bool:
    from src.common.session_value import secret_shaped_text
    if secret_shaped_text(text):
        return True
    tokens = text.split()
    stripped = ["".join(ch for ch in token if ch not in "/|:._")
                for token in tokens]
    variants = ["".join(stripped[i:i + n])
                for i in range(len(stripped))
                if any(sep in tokens[i] for sep in "/|:-_.")
                for n in (1, 2, 3, 4) if i + n <= len(stripped)
                and len(stripped[i]) <= 512]
    variants.append("".join(
        ch for ch in text
        if not unicodedata.category(ch).startswith("M")))
    return any(secret_shaped_text(variant) for variant in variants)


def _unsafe_text(text: str) -> bool:
    from src.common.principal_names import _INVISIBLE_FILLERS
    for ch in text:
        code = ord(ch)
        if 0xFDD0 <= code <= 0xFDEF or (code & 0xFFFE) == 0xFFFE:
            return True
        if ch in _INVISIBLE_FILLERS:
            return True
        category = unicodedata.category(ch)
        if category in ("Zl", "Zp"):
            return True
        if category == "Cc" and ch not in "\n\t\r":
            return True
        if category == "Cf" and ch not in "\u200c\u200d":
            return True
    return False


def judged_dispatch_text(value: Any, cap: int = 2000) -> str:
    # Exact text only: str-subclass hooks must never run (dispatch-d).
    if type(value) is not str:
        return ""
    if type(cap) is not int or cap < 0:
        cap = 2000
    # Bounded scan: padding past cap+8192 is garbage, not text.
    if len(value) > cap + 8192:
        value = value[:cap + 8192]
    text = unicodedata.normalize("NFKC", value)
    text = "".join(
        " " if unicodedata.category(ch) == "Zs" else ch
        for ch in text).strip()
    if cap <= 2000:
        text = re.sub(r" +", " ", text)
    text = text[:cap]
    if not text or _unsafe_text(text) or _split_secret(text):
        return ""
    if not any(unicodedata.category(ch)[0] in "LNS" for ch in text):
        return ""
    return text


def _vocab(value: Any, known) -> Optional[str]:
    if type(value) is not str or len(value) > 4096:
        return None
    from src.common.principal_names import shadow_fold_text
    folded = shadow_fold_text(value).strip()
    return folded if folded in known else None


def judged_cap(value: Any, default: int, high: int = 100000) -> int:
    if type(default) is not int:
        default = 0
    if type(high) is not int or high < 0:
        high = 100000
    if type(value) is not int:
        return default
    return min(high, max(0, value))


def judged_now(value: Any) -> float:
    ts = judged_timestamp(value)
    return ts if ts is not None else time.time()


def judged_dispatch_flag(value: Any) -> bool:
    return judged_approval_required(value)


def judged_approval_state(value: Any) -> Optional[str]:
    """审批状态影子拼写读真值；容器/无实质垃圾读 None。"""
    if type(value) is not str or len(value) > 4096:
        return None
    from src.common.principal_names import shadow_fold_text
    folded = shadow_fold_text(value).strip()[:64]
    if not folded or not any(
            unicodedata.category(ch)[0] in "LN" for ch in folded):
        return None
    return folded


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
    seen = set()
    for item in value[:10000]:
        if type(item) is not dict:
            continue
        fields = _shadow_fields(item, ("id",))
        if fields is None:
            continue
        item_id = judged_dispatch_id(fields.get("id"))
        if not item_id or item_id in seen:
            continue
        seen.add(item_id)
        cleaned = clean_context(item)
        for key in list(cleaned):
            if type(key) is str and key != "id" and _shadow_fields(
                    {key: 1}, ("id",)):
                cleaned.pop(key, None)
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
    if type(value) is not int:
        return 0
    return min(1000000000, max(0, value))


def judged_dispatch_status_code(value: Any) -> int:
    if type(value) is not int:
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
    fields = _shadow_fields(
        value, ("id", "space_id", "hidden", "name"))
    if fields is None:
        return None
    member = clean_context(value)
    for key in list(member):
        if type(key) is str and key not in (
                "id", "space_id", "hidden", "name") and _shadow_fields(
                {key: 1}, ("id", "space_id", "hidden", "name")):
            member.pop(key, None)
    member["id"] = judged_dispatch_id(fields.get("id"))
    member["space_id"] = judged_dispatch_id(fields.get("space_id"))
    member["hidden"] = fields.get("hidden") is True
    name = judged_dispatch_text(fields.get("name"), 200)
    if name:
        member["name"] = name
    elif "name" in member:
        member.pop("name", None)
    return member


def clean_dispatch_spec(value: Any) -> Optional[Dict[str, Any]]:
    """Preassigned spec: judged id/text/depends/metadata or None."""
    fields = _shadow_fields(value, (
        "id", "description", "task_type", "bot_id", "depends_on",
        "metadata"))
    if fields is None:
        return None
    spec_id = judged_dispatch_id(fields.get("id"))
    if not spec_id:
        return None
    raw_meta = fields.get("metadata")
    metadata = clean_context(raw_meta) if type(raw_meta) is dict else {}
    depends: List[str] = []
    seen_deps = set()
    raw_depends = fields.get("depends_on")
    if type(raw_depends) in (list, tuple):
        for item in raw_depends[:10000]:
            dep = judged_dispatch_id(item)
            if dep and dep not in seen_deps:
                seen_deps.add(dep)
                depends.append(dep)
                if len(depends) >= 1000:
                    break
    return {
        "id": spec_id,
        "description": judged_dispatch_text(fields.get("description"), 4000),
        "task_type": judged_dispatch_text(fields.get("task_type"), 64)
        or "general",
        "bot_id": judged_dispatch_id(fields.get("bot_id")),
        "depends_on": depends,
        "metadata": metadata,
    }


_DATA_LEVELS = ("public", "internal", "sensitive")


def judged_data_level(value: Any) -> Optional[str]:
    """Data level crossing IPC: known token or None (core: internal)."""
    return _vocab(value, _DATA_LEVELS)


def clean_dispatch_verdict(value: Any) -> Optional[Dict[str, Any]]:
    """Classify verdict: known fields only, flags real bool or None."""
    fields = _shadow_fields(value, (
        "level", "channel", "model_policy", "cloud_fallback",
        "credentials_in_context"))
    if fields is None:
        return None
    level = judged_data_level(fields.get("level"))
    channel = judged_dispatch_text(fields.get("channel"), 64)
    policy = judged_dispatch_text(fields.get("model_policy"), 64)
    cloud = fields.get("cloud_fallback")
    creds = fields.get("credentials_in_context")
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
        fields = _shadow_fields(last, ("content",))
        if fields is None:
            return ""
        return judged_dispatch_text(fields.get("content"), 32000)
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
    fields = _shadow_fields(
        task, ("space_id", "assignee", "human_hold"))
    if fields is None:
        return {"space_id": "", "agent_id": "", "human_hold": True,
                "present": True}
    assignee = fields.get("assignee")
    agent_fields = (_shadow_fields(assignee, ("id",))
                    if type(assignee) is dict else None)
    agent_id = (judged_dispatch_id(agent_fields.get("id"))
                if agent_fields else "")
    return {
        "space_id": judged_dispatch_id(fields.get("space_id")),
        "agent_id": agent_id,
        "human_hold": fields.get("human_hold") is True,
        "present": True,
    }


def dispatch_wake_id(value: Any) -> str:
    """Wake result -> judged wake_id or empty (never crash/repr)."""
    fields = _shadow_fields(value, ("wake_id",))
    if fields is None:
        return ""
    return judged_dispatch_id(fields.get("wake_id"))


def dispatch_claim_result(value: Any) -> Dict[str, Any]:
    """Claim result -> judged claimed/run_id/reason, fail-closed.

    Garbage or claimed-without-run-id reads not-claimed with a
    neutral reason: the caller must not run on an unknown claim
    (double-run) nor crash indexing a tampered result.
    """
    if type(value) is not dict:
        return {"claimed": False, "run_id": "",
                "reason": "dispatch_claim_unknown"}
    fields = _shadow_fields(value, ("claimed", "claim", "reason"))
    if fields is None:
        return {"claimed": False, "run_id": "",
                "reason": "dispatch_claim_unknown"}
    claim = fields.get("claim")
    claim_fields = (_shadow_fields(claim, ("run_id",))
                    if type(claim) is dict else None)
    run_id = (judged_dispatch_id(claim_fields.get("run_id"))
              if claim_fields else "")
    if fields.get("claimed") is True and run_id:
        return {"claimed": True, "run_id": run_id, "reason": ""}
    reason = judged_dispatch_text(fields.get("reason"), 128)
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
        fields = _shadow_fields(entry, ("state", "error"))
        if fields is None:
            outcome, entry_error = "failed", None
            text = judged_dispatch_text(error, 2000) or "goal run failed"
            return {"outcome": outcome, "error": text}
        state = _vocab(fields.get("state"), _TERMINAL_STATES)
        if state is None:
            # Shadow/garbage distinction: a substantive folded
            # non-terminal state is still running; pure-punct or
            # container garbage settles failed (dispatch-d).
            raw = fields.get("state")
            if type(raw) is str and len(raw) <= 4096:
                from src.common.principal_names import shadow_fold_text
                folded = shadow_fold_text(raw).strip()
                if folded and any(
                        unicodedata.category(ch)[0] in "LN"
                        for ch in folded):
                    return None
            outcome = "failed"
        else:
            outcome = "completed" if state == "completed" else "failed"
        entry_error = fields.get("error")
    else:
        outcome, entry_error = "failed", None
    text = judged_dispatch_text(error, 2000) or judged_dispatch_text(
        entry_error, 2000)
    if not text and outcome != "completed":
        text = "goal run failed"
    return {"outcome": outcome, "error": text}
