"""员工存在校验唯一权威（backend-five20 分片 B）。

model_hub / permission_center 两 service 此前各写一份逐字相同
的 ``_require_agent``（查权威注册表、把 AgentNotFoundError 翻译
成本域 NotFoundError 且保留 code）。判定只此一份；各域异常类经
``_agent_not_found_error`` 类属性注入，域语义不合并。
"""

from __future__ import annotations

from typing import Callable, Optional

__all__ = ["RequireAgentMixin"]


class RequireAgentMixin:
    """持 ``_agent_exists`` 注入缝的 service：写入前校验员工存在。"""

    _agent_exists: Optional[Callable[[str], bool]]
    _agent_not_found_error: type[Exception]

    def _require_agent(self, agent_id: str) -> str:
        """校验员工在权威注册表存在，不存在抛本域 agent_not_found。

        绝不给不存在的员工建绑定行（悬空绑定会让 resolve 误以为
        已配置）；删除绑定是清理悬空行的出口，不走此校验。
        """
        from src.workbench.agent_registry import (
            AgentNotFoundError,
            require_agent,
        )

        try:
            return require_agent(agent_id, self._agent_exists)
        except AgentNotFoundError as exc:
            raise self._agent_not_found_error(
                str(exc), code=exc.code) from exc  # type: ignore[call-arg]
