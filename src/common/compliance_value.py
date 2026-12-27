"""合规证据形状判定唯一权威（evidence-check c 20261226）。

evidence-check 已判定证据链 source/claim 形状，evidence-check-b
已判定 HD-05 bundle 形状；残留面是合规 registry 证据
（add/review/list/report）与框架 mark-implemented 证据追加：
裸串 control_ids 绝不逐字拆后误升单字控件、"false" 绝不批准
证据、容器绝不以 repr 骑行进证据/活动日志、篡改行绝不崩报告
或虚增分数。通用判定委托 memory_value，不另造第二权威。
"""
from __future__ import annotations

from typing import Any, Optional

from src.common.memory_value import (
    judged_enum,
    judged_flag,
    judged_id,
    judged_limit,
    judged_str_list,
    judged_text,
    judged_text_or_none,
)

__all__ = [
    "compliance_approved",
    "compliance_control_ids",
    "compliance_enum",
    "compliance_id",
    "compliance_limit",
    "compliance_optional_text",
    "compliance_priority",
    "compliance_text",
    "valid_enum_member",
]

_PRIORITIES = ("critical", "high", "medium", "low")


def compliance_text(value: Any, what: str) -> str:
    """Required evidence/control text: true text only, else ValueError."""
    return judged_text(value, what)


def compliance_optional_text(value: Any, what: str) -> str:
    """Optional text: empty stays empty, garbage is refused."""
    if value is None or value == "":
        return ""
    text = judged_text_or_none(value)
    if text is None:
        raise ValueError(f"invalid compliance {what}")
    return text


def compliance_id(value: Any) -> Optional[str]:
    return judged_id(value)


def compliance_control_ids(value: Any) -> list:
    """Bare string is one control id; garbage entries dropped, deduped."""
    seen: list = []
    for cid in judged_str_list(value, cap=200):
        if cid not in seen:
            seen.append(cid)
    return seen


def compliance_enum(value: Any, enum_cls: Any, what: str) -> Any:
    return judged_enum(value, enum_cls, what)


def valid_enum_member(value: Any, enum_cls: Any) -> bool:
    """Tampered-row check: only a real enum member counts."""
    return isinstance(value, enum_cls)


def compliance_approved(value: Any) -> bool:
    """Only exactly True approves evidence."""
    return judged_flag(value)


def compliance_priority(value: Any) -> str:
    text = judged_text_or_none(value)
    return text if text in _PRIORITIES else "medium"


def compliance_limit(value: Any, default: int = 50) -> int:
    return judged_limit(value, default=default, cap=10000)
