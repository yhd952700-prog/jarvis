"""门禁形状判定唯一权威（gate-check 20261226，续批 b 20261227）。

残留面：takeover 派工闸（容器身份 str() repr 进日志/查询、
paused="false" 真值误阻断、DispatchBlockedError 垃圾崩/回吐）
与 selfupgrade 门禁编排（include_frontend="false" 照跑前端门、
only 裸串子串匹配返回空表冒充无门、GateSpec 直构垃圾、
golden decision allowed="false" 假 pass、判定异常崩）。
续批 b：双引擎 sidecar 安全门（垃圾 enforce_space 关掉 Space 层、
容器身份/操作 str() 读成合法、垃圾登记表崩、密钥扫描循环/深嵌
崩且容器键 repr 骑行、审计事件原样带容器、源码扫描垃圾崩）。
通用判定委托 automation_value / dispatch_value，不另立副本。
"""
from __future__ import annotations

import math
from collections.abc import Mapping
from pathlib import Path
from typing import Any, Dict, Optional, Set, Tuple

from src.common.automation_value import identity_or_none, verdict_flag
from src.common.dispatch_value import judged_dispatch_text

__all__ = [
    "clean_block", "clean_only", "clean_tail", "gate_enforce",
    "gate_flag", "gate_identity_or_none", "gate_path",
    "gate_path_segment", "gate_registry_owner", "gate_text",
    "gate_timeout",
]


def gate_identity_or_none(value: Any) -> Optional[str]:
    return identity_or_none(value)


def gate_flag(value: Any) -> bool:
    """门禁开关/判决：只有真 True 打开/阻断。"""
    return verdict_flag(value)


def gate_enforce(value: Any) -> bool:
    """强制层开关：只有显式真 False 才降级，垃圾一律保持强制。

    与 gate_flag 相反的安全方向：enforce_space=0/""/None/[] 曾被
    真值读成关闭 Space 层（fail-open）；降级必须是调用方明写的
    False，任何垃圾形状都按最终形态强制。
    """
    return value is not False


def gate_registry_owner(
        registry: Any, key: Any) -> Tuple[bool, Optional[str]]:
    """登记表查询判定：(登记表可用, 判定后的归属身份或 None)。

    非 Mapping 登记表读不可用（调用方拒绝，不崩）；归属值只认
    有界单行身份，容器/数字/空读 None（未知），绝不 repr 回吐。
    """
    if not isinstance(registry, Mapping):
        return False, None
    judged_key = gate_identity_or_none(key)
    if judged_key is None:
        return True, None
    try:
        owner = registry.get(judged_key)
    except Exception:
        return False, None
    return True, gate_identity_or_none(owner)


def gate_path_segment(key: Any) -> str:
    """载荷路径段：只认有界单行文本键，垃圾键读占位不 repr。"""
    return gate_identity_or_none(key) or "<invalid-key>"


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
