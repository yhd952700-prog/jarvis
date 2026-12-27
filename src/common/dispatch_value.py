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
    "clean_dispatch_item", "clean_overflow", "judged_approval_state",
    "judged_cap", "judged_dispatch_flag", "judged_dispatch_id",
    "judged_dispatch_text", "judged_now",
]


def judged_dispatch_id(value: Any) -> str:
    return judged_delegate_id(value)


def judged_dispatch_text(value: Any, cap: int = 2000) -> str:
    if not isinstance(value, str):
        return ""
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
    if not isinstance(value, str):
        return None
    return value.strip().lower()[:64]


def clean_dispatch_item(task: Any) -> Dict[str, Any]:
    """任务条目清洗：非 dict 显性拒绝，敏感键递归剥离。"""
    if not isinstance(task, dict):
        raise ValueError("dispatch task must be a dict")
    return clean_context(task)


def clean_overflow(value: Any) -> List[Dict[str, Any]]:
    """溢出区读面清洗：只认带判定 id 的 dict 条目。"""
    if not isinstance(value, list):
        return []
    out: List[Dict[str, Any]] = []
    for item in value:
        if not isinstance(item, dict):
            continue
        item_id = judged_dispatch_id(item.get("id"))
        if not item_id:
            continue
        cleaned = clean_context(item)
        cleaned["id"] = item_id
        out.append(cleaned)
    return out
