"""发布记录形状判定唯一权威（release-check 20261226）。

upgrade/download/manifest 已覆盖升级模型、下载与清单文件；本模块
管发布记录（RECORD.json）适配层的 typed-fact 提取诚实性：验收
12 项/八件套只有真 ``True`` 算过（``"false"``/1/容器绝不假过），
``baseline_trusted`` 只有真 ``True`` 算可信，文本字段容器绝不
``str()`` repr 骑行成非空，changes 裸串绝不逐字拆、空白/容器
条目绝不计数。commit/sha256/验收计数判定仍归双引擎 TS 核心，
本模块只保证送进核心的事实不造假。通用判定委托 upgrade_value，
不另立副本。
"""
from __future__ import annotations

from typing import Any, Optional, Sequence

from src.common.upgrade_value import judged_flag, judged_required_text

__all__ = [
    "judged_baseline_trusted", "judged_changes", "judged_checklist",
    "judged_record_field_empty", "judged_record_text",
]


def judged_baseline_trusted(value: Any) -> bool:
    """只有真 True 为可信基线；"false"/1/容器一律 False。"""
    return judged_flag(value)


def judged_record_text(value: Any) -> str:
    """文本原样；容器/数字/None/空白读 ""（由核心按空字段拒绝）。"""
    text = judged_required_text(value)
    return text if text is not None else ""


def judged_record_field_empty(value: Any) -> bool:
    return judged_required_text(value) is None


def judged_changes(value: Any) -> Optional[list[str]]:
    """changes 须为非空白字符串列表；坏形状读 None，空表读 []。"""
    if not isinstance(value, (list, tuple)):
        return None
    out: list[str] = []
    for entry in value:
        text = judged_required_text(entry)
        if text is None:
            return None
        out.append(text)
    return out


def judged_checklist(value: Any, keys: Sequence[str]) -> list[bool]:
    """验收/八件套逐项真值：非 dict 全 False，值只有真 True。"""
    if not isinstance(value, dict):
        return [False] * len(keys)
    return [judged_flag(value.get(key)) for key in keys]
