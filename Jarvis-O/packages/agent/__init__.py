"""agent — 十源 packages 层 facade.

员工模型 + agent 绑定面（十源 ULTRON/VISION）。旧 AgentFactory/角色目录
已于 2026-12-19 后端融合第六批 B 删除（生产引用 0），本 facade 改指
src.ai.agent_bindings + src.ai.employee，不再双写。
"""

from src.ai.agent_bindings import AgentMemory, AgentPolicy
from src.ai.employee import Agent, AgentStatus, Employee, AgentPool, EmployeeTask

__all__ = [
    "AgentMemory",
    "AgentPolicy",
    "Agent",
    "AgentStatus",
    "Employee",
    "AgentPool",
    "EmployeeTask",
]
