"""排程残留面形状判定唯一权威（scheduler-check 2026-12-27）。

工作流调度器 / 托管宿主 / 租约预检共用：拍间隔与停机超时
有限有界、启用旗标只认真 True（存量 1 同 workflow 口径）、
根路径真路径、事件过滤只认标量。垃圾读默认/空/不匹配，
绝不让 "false" 启动线程或触发已停用流程、Inf 间隔睡死、
容器 repr 冒充过滤值。原语委托 supervisor/workflow/worker
判定，不另立一套。
"""
from __future__ import annotations

from pathlib import Path
from typing import Any, Optional

from src.common.supervisor_value import clean_path, clean_seconds
from src.common.workflow_value import (
    workflow_bool_or_none,
    workflow_label_or_none,
)

MAX_TICK_INTERVAL = 3600.0
MAX_STOP_TIMEOUT = 3600.0
MAX_SUBSCRIPTIONS = 1000


def tick_interval(value: Any, default: float = 5.0) -> float:
    """调度拍间隔：有限正数封顶、最小 1 秒；垃圾回默认不崩。"""
    judged = clean_seconds(
        value, minimum=0.0, exclusive_minimum=True,
        maximum=MAX_TICK_INTERVAL)
    if judged is None:
        return default
    return max(1.0, judged)


def stop_timeout(value: Any, default: float = 5.0) -> float:
    """停机等待上限：有限正数封顶；Inf/垃圾回默认，停机不挂死。"""
    judged = clean_seconds(
        value, minimum=0.0, exclusive_minimum=True,
        maximum=MAX_STOP_TIMEOUT)
    return default if judged is None else judged


def root_path(value: Any) -> Optional[Path]:
    """实例根：None 读 None（调用方走默认）；垃圾读 None 供拒绝。"""
    if value is None:
        return None
    return clean_path(value)


def enabled_flag(value: Any) -> bool:
    """启用只认真 True/1；"false" 绝不读成开。"""
    return workflow_bool_or_none(value) is True


def label_or_empty(value: Any) -> str:
    """身份/键/事件名：有界单行真文本，垃圾读空。"""
    return workflow_label_or_none(value) or ""


def filter_matches(config: Any, payload: Any) -> bool:
    """事件过滤：config/payload 必须 dict；过滤值只认标量。

    无 filters 照旧全匹配；容器期望/实际不 str() 化比较，
    repr 冒充不了过滤值。
    """
    if not isinstance(config, dict) or not isinstance(payload, dict):
        return False
    filters = config.get("filters")
    if not isinstance(filters, dict) or not filters:
        return True
    for key, expected in filters.items():
        if not isinstance(key, str):
            return False
        actual = payload.get(key)
        if actual is None or isinstance(actual, (dict, list, tuple, set)):
            return False
        if isinstance(expected, (dict, list, tuple, set)) or expected is None:
            return False
        if str(actual) != str(expected):
            return False
    return True
