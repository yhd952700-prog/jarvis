"""organization — 十源 packages 层 facade。

组织 / 团队编排：唯一权威 TeamOrchestrator（src.ai.orchestration）+
员工模型。旧 src.ai.organization 派活面已于 2026-12-19 五家融合
第五批删除（生产导入 0），本 facade 改指唯一权威，不再双写。
"""

from src.ai.orchestration import TeamOrchestrator

from src.ai.employee import (
    Employee,
    AgentPool,
)

__all__ = [
    "TeamOrchestrator",
    "Employee",
    "AgentPool",
]
