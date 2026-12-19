"""多智能体团队快速入门（现行 API）。

演示：
1. 事件唯一权威 kernels/event EventBus 发布/订阅；
2. TeamService 队长派活（编排唯一权威 TeamOrchestrator，登记
   delegation_registry 唯一面，跨 Space/环/超深 fail-closed）。

运行方式：
    python examples/quickstart/multi_agent_team.py
"""

import os
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "src"))

from kernels.event import get_event_bus, publish_event, subscribe_event
from src.ai.providers import get_provider
from src.ai.team_service import TeamService


def demo_event_bus() -> None:
    """事件唯一权威 EventBus：订阅后发布，订阅者收到。"""
    print("=" * 60)
    print("  示例 1：事件总线（kernels/event EventBus）")
    print("=" * 60)
    received = []
    subscribe_event("example.team", received.append)
    publish_event("example.team", "multi_agent_team", {"task": "demo"})
    print(f"  stream_id={get_event_bus().stream_id} received={len(received)}")


def create_research_team() -> TeamService:
    """建队：队长 + 查资料/整理/提醒/写代码固定角色（按需出现）。"""
    print("=" * 60)
    print("  示例 2：创建多智能体团队")
    print("=" * 60)
    provider = get_provider()
    print(f"[1/2] 已获取 Provider: {provider.__class__.__name__}")
    service = TeamService(provider=provider)
    print(f"[2/2] 队长: {service.manager_id}")
    return service


def run_team_workflow(service: TeamService, task: str) -> dict:
    """队长 dispatch 派活给查资料员，异步执行并登记唯一面。"""
    result = service.dispatch("example-user", "researcher", task)
    print(f"派活结果: {result}")
    return result


def main() -> None:
    demo_event_bus()
    service = create_research_team()
    run_team_workflow(service, "收集 AI 行业发展历史资料")
    time.sleep(0.2)


if __name__ == "__main__":
    main()
