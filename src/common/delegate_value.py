"""委派形状判定唯一权威（delegate-check 20261226）。

委派登记准入判定在 TS 核（chain-check 已硬化 id/链/暂停）；
本模块管残留面：DelegationRecord 直构、finish/recent 键、
Bot 分派子任务（a2b delegate_subtask）、队长派活工具
（delegate_to_team / team dispatch）的声明字段。容器绝不
str() repr 落盘/进审批，裸串链绝不逐字拆，``"false"`` 绝不
真值读成需审批，无可见字标题绝不建审批，步数/超时垃圾绝不
照收。通用 id/文本/旗标判定委托 chain_value/upgrade_value。
"""
from __future__ import annotations

import math
import unicodedata
from typing import Any, Optional, Tuple

from src.common.chain_value import judged_chain_ids, judged_id, judged_text
from src.common.sanitize_value import judged_text as _raw_text
from src.common.upgrade_value import judged_flag

__all__ = [
    "DELEGATE_ROLES", "DELEGATE_STATUSES", "judged_approval_required",
    "judged_chain", "judged_danger_kind", "judged_delegate_id",
    "judged_delegate_text", "judged_role", "judged_status",
    "judged_step_total", "judged_timeout", "judged_timestamp",
    "judged_title", "judged_principal", "judged_action",
    "judged_capabilities", "judged_trust", "judged_params",
    "judged_space_id",
]

DELEGATE_STATUSES = ("active", "completed", "failed", "cancelled")
DELEGATE_ROLES = ("researcher", "analyst", "reminder", "coder")
_TITLE_CAP = 500
_STEP_CAP = 10000


def judged_delegate_id(value: Any) -> str:
    return judged_id(value)


def judged_delegate_text(value: Any, cap: int = 500) -> str:
    return judged_text(value, cap)


def _visible(text: str) -> bool:
    return any(not unicodedata.category(ch).startswith(("C", "Z"))
               for ch in text)


def judged_title(value: Any) -> Optional[str]:
    """标题须为有可见字的文本，封顶；容器/隐形/空白读 None。"""
    text = judged_text(value, _TITLE_CAP)
    text = text.strip()
    if not text or not _visible(text):
        return None
    return text


def judged_chain(value: Any) -> Tuple[str, ...]:
    return judged_chain_ids(value)


def judged_status(value: Any) -> Optional[str]:
    text = judged_text(value, 32).strip()
    return text if text in DELEGATE_STATUSES else None


def judged_role(value: Any) -> Optional[str]:
    text = judged_text(value, 64).strip().lower()
    return text if text in DELEGATE_ROLES else None


def judged_danger_kind(value: Any, known: Any) -> Optional[str]:
    raw = _raw_text(value)
    if raw is None:
        return None
    text = raw.strip()[:64]
    if not text:
        return ""
    return text if text in known else None


def judged_approval_required(value: Any) -> bool:
    return judged_flag(value)


def judged_step_total(value: Any) -> Optional[int]:
    if isinstance(value, bool) or not isinstance(value, int):
        return None
    if value < 1 or value > _STEP_CAP:
        return None
    return value


def judged_timeout(value: Any) -> Optional[float]:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    out = float(value)
    if not math.isfinite(out) or out <= 0 or out > 600:
        return None
    return out


def judged_timestamp(value: Any) -> Optional[float]:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    out = float(value)
    if not math.isfinite(out) or out < 0:
        return None
    return out


def judged_principal(value: Any) -> str:
    """委派主体须为有界单 token 文本，容器/空白读空（fail-closed）。"""
    text = judged_text(value, 200).strip()
    if not text or any(ch.isspace() for ch in text):
        return ""
    return text


def judged_action(value: Any) -> str:
    return judged_principal(value)


def judged_capabilities(value: Any) -> Tuple[str, ...]:
    """能力名单判定：裸串是一个能力（绝不子串命中），容器逐项判定。"""
    if isinstance(value, str):
        one = judged_principal(value)
        return (one,) if one else ()
    if isinstance(value, (list, tuple, set, frozenset)):
        out = []
        for item in value:
            one = judged_principal(item)
            if one and one not in out:
                out.append(one)
        return tuple(out)
    return ()


def judged_trust(value: Any) -> Optional[float]:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    out = float(value)
    return out if math.isfinite(out) else None


def judged_params(value: Any) -> Optional[dict]:
    if value is None:
        return {}
    return dict(value) if isinstance(value, dict) else None


def judged_space_id(value: Any) -> str:
    """Space 归属判定：容器绝不 str() 化冒充同 Space，垃圾读空。"""
    return judged_principal(value)


# --- delegate-check-c: dual adapter envelope + verdict refill ---
from src.common.failure_value import (
    failure_error_parts as _failure_error_parts,
    failure_method_or_none as _failure_method_or_none,
    failure_params_or_none as _failure_params_or_none,
    failure_space_or_none as _failure_space_or_none,
    failure_text_or_empty as _failure_text_or_empty,
)

__all__ += [
    "delegate_envelope_space", "delegate_error_parts",
    "delegate_method_or_none", "delegate_params_or_none",
    "delegate_refusal_reason", "delegate_verdict_or_none",
]

DELEGATE_REJECT_REASONS = (
    "missing_attribution", "parent_child_space_mismatch",
    "parent_space_mismatch", "child_space_mismatch", "cycle",
    "depth_exceeded", "spawn_paused",
)
_FACT_BOOLS = (
    "parent_present", "child_present", "parent_space_present",
    "child_space_present", "declared_space_present",
    "parent_child_space_equal", "parent_declared_space_equal",
    "child_declared_space_equal", "child_equals_parent",
    "child_in_chain", "spawn_paused",
)


def delegate_envelope_space(value: Any) -> str:
    """Bounded single-token envelope Space; garbage reads global bucket."""
    return _failure_space_or_none(value) or "global_legacy"


def delegate_method_or_none(value: Any, methods: Any) -> Optional[str]:
    return _failure_method_or_none(value, methods)


def delegate_params_or_none(value: Any) -> Optional[dict]:
    """Real mapping params, secret-named keys dropped; else None."""
    return _failure_params_or_none(value)


def delegate_error_parts(error: Any) -> dict:
    parts = _failure_error_parts(error)
    if parts["message"] == "model failure core refused":
        parts["message"] = "delegation registry core refused"
    return parts


def delegate_refusal_reason(value: Any) -> str:
    text = _failure_text_or_empty(value, 128)
    return text or "refused"


def _reject_fact_holds(reason: str, f: dict) -> bool:
    if reason == "missing_attribution":
        return not f["parent_present"] or not f["child_present"]
    if reason == "parent_child_space_mismatch":
        return (f["parent_space_present"] and f["child_space_present"]
                and not f["parent_child_space_equal"])
    if reason == "parent_space_mismatch":
        return (f["declared_space_present"] and f["parent_space_present"]
                and not f["parent_declared_space_equal"])
    if reason == "child_space_mismatch":
        return (f["declared_space_present"] and f["child_space_present"]
                and not f["child_declared_space_equal"])
    if reason == "cycle":
        return f["child_equals_parent"] or f["child_in_chain"]
    if reason == "depth_exceeded":
        return f["chain_length"] + 1 > f["max_depth"]
    if reason == "spawn_paused":
        return f["spawn_paused"]
    return False


def delegate_verdict_or_none(verdict: Any, facts: Any) -> Optional[dict]:
    """Only the TS core's true verdict shape, consistent with facts.

    A tampered ``accept`` must never bypass a reject fact (pause,
    cycle, Space mismatch, depth); a reject reason must hold in
    the facts sent. Extra/secret keys, garbage source/depth and
    non-mapping verdicts read None (caller fail-closed).
    """
    if type(verdict) is not dict or type(facts) is not dict:
        return None
    if set(dict.keys(verdict)) != {"decision", "reason",
                                    "space_source", "depth"}:
        return None
    if set(dict.keys(facts)) != set(_FACT_BOOLS) | {
            "chain_length", "max_depth"}:
        return None
    f = {k: dict.get(facts, k) for k in dict.keys(facts)}
    if any(type(f[k]) is not bool for k in _FACT_BOOLS):
        return None
    if type(f["chain_length"]) is not int \
            or not 0 <= f["chain_length"] <= 10000:
        return None
    if type(f["max_depth"]) is not int \
            or not 1 <= f["max_depth"] <= 32:
        return None
    decision = dict.get(verdict, "decision")
    reason = dict.get(verdict, "reason")
    source = dict.get(verdict, "space_source")
    depth = dict.get(verdict, "depth")
    expected_source = (
        "declared" if f["declared_space_present"]
        else "parent" if f["parent_space_present"]
        else "child" if f["child_space_present"] else "none")
    if source != expected_source:
        return None
    if type(depth) is not int or depth != f["chain_length"] + 1:
        return None
    if decision == "accept":
        if reason is not None:
            return None
        if any(_reject_fact_holds(r, f)
               for r in DELEGATE_REJECT_REASONS):
            return None
    elif decision == "reject":
        if reason not in DELEGATE_REJECT_REASONS:
            return None
        if not _reject_fact_holds(reason, f):
            return None
    else:
        return None
    return {"decision": decision, "reason": reason,
            "space_source": source, "depth": depth}
