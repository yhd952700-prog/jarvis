"""runtime — 十源 packages 层 facade.

Agent Runtime 生命周期 + Space 作用域核心（Hermes 移植）

复用 src/ 的真实实现（不重写，NO-FAKE）。
"""

from src.ai.agent_factory import (
    AgentRuntimeService,
)

from src.ai.agent_runtime import (
    AgentRuntime,
)

from src.ai.runtime_scope import (
    bind_space_scope,
    current_scope,
)

__all__ = [
    "AgentRuntimeService",
    "AgentRuntime",
    "bind_space_scope",
    "current_scope",
]
