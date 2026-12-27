"""门禁形状判定唯一权威（gate-check 20261226）。

残留面：takeover 派工闸（容器身份 str() repr 进日志/查询、
paused="false" 真值误阻断、DispatchBlockedError 垃圾崩/回吐）
与 selfupgrade 门禁编排（include_frontend="false" 照跑前端门、
only 裸串子串匹配返回空表冒充无门、GateSpec 直构垃圾、
golden decision allowed="false" 假 pass、判定异常崩）。
通用判定委托 automation_value / dispatch_value，不另立副本。
"""
from __future__ import annotations

import math
from pathlib import Path
from typing import Any, Dict, Optional, Set

from src.common.automation_value import identity_or_none, verdict_flag
from src.common.dispatch_value import judged_dispatch_text

__all__ = [
    "clean_block", "clean_only", "clean_tail", "gate_flag",
    "gate_identity_or_none", "gate_path", "gate_text", "gate_timeout",
]


def gate_identity_or_none(value: Any) -> Optional[str]:
    return identity_or_none(value)


def gate_flag(value: Any) -> bool:
    """门禁开关/判决：只有真 True 打开/阻断。"""
    return verdict_flag(value)


def gate_text(value: Any, cap: int = 500) -> str:
    return judged_dispatch_text(value, cap)


def clean_block(block: Any) -> Dict[str, Any]:
    """派工阻断载荷清洗：垃圾读默认阻断，绝不回吐容器。"""
    data = block if isinstance(block, dict) else {}
    message = gate_text(data.get("message")) or "派工已阻断"
    return {
        "bot_id": gate_identity_or_none(data.get("bot_id")) or "",
        "taken_over": gate_flag(data.get("taken_over")),
        "paused": gate_flag(data.get("paused")),
        "code": gate_identity_or_none(data.get("code"))
        or "bot_dispatch_blocked",
        "dispatch_blocked": True,
        "message": message,
    }


def clean_only(value: Any) -> Optional[Set[str]]:
    """only 门名集合：None=全跑；裸串=一个门名；垃圾显性拒绝。"""
    if value is None:
        return None
    if isinstance(value, str):
        name = gate_text(value, 200)
        return {name} if name else set()
    if isinstance(value, (list, tuple, set, frozenset)):
        return {name for item in value
                if (name := gate_text(item, 200))}
    raise ValueError("only must be a gate name or a list of gate names")


def clean_tail(text: Any, lines: Any = 12) -> str:
    if not isinstance(text, str):
        return ""
    count = lines if type(lines) is int else 12
    count = min(200, max(1, count))
    parts = [line for line in text.strip().splitlines() if line.strip()]
    return "\n".join(parts[-count:])


def gate_path(value: Any) -> Path:
    if isinstance(value, Path):
        return value
    if isinstance(value, str) and value.strip() and "\x00" not in value:
        return Path(value)
    raise ValueError("repo path must be text or Path")


def gate_timeout(value: Any) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError("gate timeout must be a finite positive number")
    timeout = float(value)
    if not math.isfinite(timeout) or timeout <= 0:
        raise ValueError("gate timeout must be a finite positive number")
    return timeout
