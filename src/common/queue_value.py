"""队列形状判定唯一权威（queue-check 20261226）。

文件写队列与知识入库队列的声明字段来自调用方输入：
容器 path/owner/space 绝不 str() repr 成身份，NaN/inf
超时绝不挂死或崩，``"false"`` 绝不真值读成旗标，
垃圾上限绝不崩/无界，敏感键绝不随 snapshot/metadata
骑行。通用判定委托 dispatch_value / duration_value /
memory_value，不另立副本。
"""
from __future__ import annotations

from typing import Any, Dict, Optional

from src.common.dispatch_value import (
    judged_cap, judged_dispatch_flag, judged_dispatch_id,
    judged_dispatch_text)
from src.common.duration_value import clamped_duration
from src.common.memory_value import clean_context

__all__ = [
    "clean_queue_mapping", "judged_queue_cap", "judged_queue_count",
    "judged_queue_flag", "judged_queue_id", "judged_queue_path",
    "judged_queue_text", "judged_queue_timeout",
]


def judged_queue_id(value: Any) -> str:
    return judged_dispatch_id(value)


def judged_queue_text(value: Any, cap: int = 512) -> str:
    return judged_dispatch_text(value, cap)


def judged_queue_path(value: Any) -> str:
    """路径须为有界文本；容器/空读空（绝不 repr 成锁身份）。"""
    if not isinstance(value, str):
        return ""
    return value.strip()[:4096]


def judged_queue_flag(value: Any) -> bool:
    return judged_dispatch_flag(value)


def judged_queue_cap(value: Any, default: int = 32,
                     high: int = 10000) -> int:
    """队列上限：只认真整数，钳 [1, high]，垃圾读默认。"""
    cap = judged_cap(value, default, high)
    return max(1, cap)


def judged_queue_count(value: Any) -> int:
    """计数读面：只认非负真整数，垃圾/负/NaN 读 0。"""
    if isinstance(value, bool) or not isinstance(value, int):
        return 0
    return max(0, value)


def judged_queue_timeout(value: Any, default: float,
                         high: float = 3600.0) -> float:
    """超时判定委托 duration 唯一权威；垃圾读安全默认。"""
    result = clamped_duration(value, default=default, low=0.0, high=high)
    return result if result > 0 else float(default)


def clean_queue_mapping(value: Any) -> Optional[Dict[str, Any]]:
    """映射清洗：非 dict 读 None，敏感键递归剥离。"""
    if not isinstance(value, dict):
        return None
    return clean_context(value)
