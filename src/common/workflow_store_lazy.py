"""workflow store 懒解析唯一权威（backend-five18 分片 B）。

desktop_control 与 computer.terminal 两服务此前各写一份逐字相同
的 ``_store()``：注入的 store 优先，否则懒取
``get_workflow_store()`` 单例，取不到返回 None（调用方 fail-closed
拒绝执行，绝不无账执行）。workflow.store 延迟导入，避免冷导入
拉起整套 store 与循环导入。
"""
from __future__ import annotations

from typing import Any, Optional

from src.common.workflow_value import workflow_store_like

__all__ = ["WorkflowStoreLazyMixin"]


class WorkflowStoreLazyMixin:
    """子类 ``__init__`` 须设置 ``self._workflow_store``（可为 None）。"""

    _workflow_store: Optional[Any] = None

    def _store(self) -> Optional[Any]:
        if self._workflow_store is not None:
            # Garbage injection reads no store (fail-closed deny),
            # never a string/int handed to approval callers.
            return self._workflow_store if workflow_store_like(
                self._workflow_store) else None
        try:
            from src.workflow.store import get_workflow_store

            store = get_workflow_store()
            self._workflow_store = store if workflow_store_like(store) else None
        except Exception:  # noqa: BLE001 - no store => fail-closed below
            return None
        return self._workflow_store
