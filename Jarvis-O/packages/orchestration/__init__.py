"""orchestration — 十源 packages 层 facade.

TeamOrchestrator 编排（Orchestrator 唯一权威，委派登记唯一面）

复用 src/ 的真实实现（不重写，NO-FAKE）。
"""

from src.ai.orchestration import (
    TeamOrchestrator,
)

__all__ = [
    "TeamOrchestrator",
]
