"""用户通知文案截断唯一权威（backend-five11 分片D 收敛）。

alert_push / approval_push / goal_notify 此前各写一份逐字相同的
``_shorten``。本模块是唯一实现，三处保留原名委托。
"""
from __future__ import annotations

from typing import Any


def shorten_text(text: Any, limit: int) -> str:
    """折叠空白后截断到 ``limit`` 字，超长以省略号收尾。"""
    value = " ".join(str(text or "").split())
    if len(value) <= limit:
        return value
    return value[: limit - 1].rstrip() + "…"


__all__ = ["shorten_text"]
