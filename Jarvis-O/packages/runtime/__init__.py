"""runtime — 十源 packages 层 facade.

Agent Runtime 生命周期 + Space 作用域核心（Hermes 移植）。旧
AgentRuntimeService 包装层已于 2026-12-19 后端融合第六批 B 删除
（生产引用 0，生命周期在 employee.Agent 本体），只留唯一权威。
"""

from src.ai.agent_runtime import AgentRuntime
from src.ai.runtime_scope import bind_space_scope, current_scope

__all__ = [
    "AgentRuntime",
    "bind_space_scope",
    "current_scope",
]
