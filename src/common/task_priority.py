"""任务优先级唯一语义（调度排序 / aging 单一权威）。

档位与既有 ``src/ai/goal_task_graph.GoalDefinition.priority``
逐字对齐：``low / medium / high / critical``，默认 ``medium``，
不造第二套。输入别名仅在边界归一：``urgent -> critical``、
``normal -> medium``（派单口语），落盘一律 canonical 四档。
``goal_task_graph.TaskNode.priority`` 的 int 0-10 映射：
>=9 critical、7-8 high、4-6 medium、<=3 low。

调度口径（写死可测）：
* 有效优先级 = 基础档 + aging 升档；每等待
  ``AGING_PROMOTION_SECONDS``（4 小时）升一档，封顶 critical；
* 排序：有效档降序，同有效档按创建时间升序（FIFO），
  再按 id 升序定序；
* 封顶后老任务靠 FIFO 排在新 critical 前面，低优先级
  不会被源源不断的高优先级饿死。
"""

from __future__ import annotations

import time
from typing import Any, Optional

PRIORITIES = ("low", "medium", "high", "critical")
DEFAULT_PRIORITY = "medium"
PRIORITY_RANK = {name: rank for rank, name in enumerate(PRIORITIES)}
_PRIORITY_ALIASES = {"urgent": "critical", "normal": "medium"}
AGING_PROMOTION_SECONDS = 4 * 3600


def normalize_priority(value: Any, *, strict: bool = False) -> Optional[str]:
    """归一到 canonical 四档；认不出时 strict 抛 ValueError，
    否则返回 None（调用方决定保留旧值或落默认）。"""
    if value is None or isinstance(value, bool):
        if strict:
            raise ValueError(f"未知优先级：{value!r}；可选 {', '.join(PRIORITIES)}")
        return None
    if isinstance(value, (int, float)):
        number = float(value)
        if number >= 9:
            return "critical"
        if number >= 7:
            return "high"
        if number >= 4:
            return "medium"
        return "low"
    text = str(value).strip().lower()
    if text in PRIORITY_RANK:
        return text
    if text in _PRIORITY_ALIASES:
        return _PRIORITY_ALIASES[text]
    if strict:
        raise ValueError(
            f"未知优先级：{value!r}；可选 {', '.join(PRIORITIES)}"
            "（别名 urgent/normal）")
    return None


def effective_priority(
    priority: Any,
    created_at_epoch: Optional[float],
    *,
    now: Optional[float] = None,
) -> str:
    """基础档 + aging 升档（4 小时/档，封顶 critical）。"""
    base = normalize_priority(priority) or DEFAULT_PRIORITY
    rank = PRIORITY_RANK[base]
    if created_at_epoch:
        wait = max(0.0, (time.time() if now is None else float(now))
                   - float(created_at_epoch))
        rank = min(len(PRIORITIES) - 1,
                   rank + int(wait // AGING_PROMOTION_SECONDS))
    return PRIORITIES[rank]


def priority_sort_key(
    priority: Any,
    created_at_epoch: Optional[float],
    tie_id: str = "",
    *,
    now: Optional[float] = None,
) -> tuple:
    """升序 sort key = 调度顺序（有效档降序、FIFO、id 定序）。"""
    effective = effective_priority(priority, created_at_epoch, now=now)
    return (-PRIORITY_RANK[effective],
            float(created_at_epoch) if created_at_epoch else float("inf"),
            str(tie_id or ""))


__all__ = [
    "AGING_PROMOTION_SECONDS",
    "DEFAULT_PRIORITY",
    "PRIORITIES",
    "PRIORITY_RANK",
    "effective_priority",
    "normalize_priority",
    "priority_sort_key",
]
