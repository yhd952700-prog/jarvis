"""Breach 通知期限判定唯一权威（backend-five20 分片 B）。

GDPR（72 小时）与 HIPAA（60 天）此前各写一份逐字相同的
deadline 推导（``__post_init__``：未显式给期限则 detected_at
+ 窗口）与窗口判定（manager 按 id 查 breach、未知回 False、
``time.time() < notification_deadline``）。窗口长度是各框架
法规参数，经类属性声明；框架字段面不合并。
"""

from __future__ import annotations

import time
from typing import Any, ClassVar

__all__ = ["BreachDeadlineMixin", "BreachWindowMixin"]


class BreachDeadlineMixin:
    """dataclass breach 记录：期限缺省为发现时刻 + 法规窗口。"""

    detected_at: float
    notification_deadline: float
    _notification_window_seconds: ClassVar[float]

    def __post_init__(self) -> None:
        if self.notification_deadline == 0.0:
            self.notification_deadline = (
                self.detected_at + self._notification_window_seconds)


class BreachWindowMixin:
    """持 ``_breaches`` 表的 manager：是否仍在通知窗口内。"""

    _breaches: dict[str, Any]

    def is_within_notification_window(self, breach_id: str) -> bool:
        breach = self._breaches.get(breach_id)
        if breach is None:
            return False
        return time.time() < breach.notification_deadline
