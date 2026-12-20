"""必填名称清理唯一权威（backend-five17 分片 B）。

此前 ai.budget / gateway.employees_ext / gateway.skill_bindings
各写一份 strip+非空+上限判定。异常类型/上限/控制字符口径由
调用方绑定；brand（空白折叠）与 org_templates（normalize+
reject_unsafe）语义不同，刻意分离。
"""
from __future__ import annotations

from typing import Any


def clean_required_name(value: Any, *, label: str, limit: int,
                        error: type[Exception],
                        reject_control: bool = False) -> str:
    text = str(value or "").strip()
    if not text:
        raise error(f"{label}不能为空。")
    if len(text) > limit:
        raise error(f"{label}最多 {limit} 个字符。")
    if reject_control and any(ord(ch) < 32 for ch in text):
        raise error(f"{label}不能包含控制字符。")
    return text


__all__ = ["clean_required_name"]
