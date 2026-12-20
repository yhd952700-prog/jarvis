"""死信钩子注册唯一权威（backend-five20 分片 B）。

tasks.local_scheduler 与 workers.process_supervisor 此前各写
一份逐字相同的 ``on_dead_letter``（callable 校验 + 追加钩子表）
与同一 ``DeadLetterHook`` 类型别名。注册判定只此一份；钩子
触发时机与载荷仍归各自调度/监督逻辑。
"""

from __future__ import annotations

from typing import Any, Callable

__all__ = ["DeadLetterHook", "DeadLetterHooksMixin"]

DeadLetterHook = Callable[[dict[str, Any]], None]


class DeadLetterHooksMixin:
    """持 ``_dead_letter_hooks`` 表的对象：注册死信回调。"""

    _dead_letter_hooks: list[DeadLetterHook]

    def on_dead_letter(self, hook: DeadLetterHook) -> None:
        """注册死信回调（重试/上限耗尽时调用，入参为状态快照）。"""
        if not callable(hook):
            raise ValueError("on_dead_letter() needs a callable")
        self._dead_letter_hooks.append(hook)
