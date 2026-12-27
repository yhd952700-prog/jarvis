"""版本标记形状判定唯一权威（version-check 20261226 续批）。

前批 version-check 管产品版一致性/运行时钉版，registry-check-b 管
版本/迁移注册表；本模块管数据 schema 版本标记形状：schema 版本
只认真整数 >=1（bool/float/字符串/容器绝不强转），降级确认只有
真 True（"false" 绝不放行），文本字段容器绝不 repr 骑行。旗标/
必填文本判定委托 upgrade_value，不另立副本。
"""
from __future__ import annotations

from typing import Any, Optional

from src.common.sanitize_value import judged_text
from src.common.upgrade_value import judged_flag, judged_required_text

_SCHEMA_CAP = 10**9


def judged_schema_version(value: Any) -> Optional[int]:
    """数据 schema 版本：真 int 且 1..cap，其余读 None。"""
    if isinstance(value, bool) or not isinstance(value, int):
        return None
    if value < 1 or value > _SCHEMA_CAP:
        return None
    return value


def judged_marker_text(value: Any) -> Optional[str]:
    """标记文本字段：None 读空串，文本原样，其余读 None（损坏）。"""
    if value is None:
        return ""
    return judged_text(value)


__all__ = [
    "judged_flag", "judged_marker_text", "judged_required_text",
    "judged_schema_version",
]
