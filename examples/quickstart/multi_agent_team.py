"""多智能体团队快速入门（现行 API）。

演示：
1. 事件唯一权威 kernels/event EventBus 发布/订阅；
2. MultiAgentTeam hire 队员 + delegate_async 派活（登记
   delegation_registry 唯一面，跨 Space/环/超深 fail-closed）。

运行方式：
    python examples/quickstart/multi_agent_team.py
"""

import os
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "src"))

from ai.collaboration import MultiAgentTeam, Role
from ai.providers import get_provider
from kernels.event import get_event_bus, publish_event, subscribe_event


def demo_event_bus() -> None:
    """事件唯一权威 EventBus：订阅后发布，订阅者收到。"""
    print("=" * 60)
    print("  示例 1：事件总线（kernels/event EventBus）")
    print("=" * 60)
    received = []
    subscribe_event("example.team", received.append)
    publish_event("example.team", "multi_agent_team", {"task": "demo"})
    print(f"  stream_id={get_event_bus().stream_id} received={len(received)}")


def create_research_team() -> MultiAgentTeam:
    """建队：队长 + 研究员 + 分析师（hire 直构队员）。"""
    print("=" * 60)
    print("  示例 2：创建多智能体团队")
    print("=" * 60)
    provider = get_provider()
    print(f"[1/2] 已获取 Provider: {provider.__class__.__name__}")
    team = MultiAgentTeam(name="research-team", provider=provider)
    team.hire(Role.MANAGER, name="manager-1")
    team.hire(Role.RESEARCHER, name="researcher-1")
    team.hire(Role.ANALYST, name="analyst-1")
    print(f"[2/2] 团队成员: {sorted(team.members)}")
    return team


def run_team_workflow(team: MultiAgentTeam, task: str) -> dict:
    """队长 delegate_async 派活给研究员，异步执行并登记唯一面。"""
    manager_id = team.member_ids(Role.MANAGER)[0]
    result = team.delegate_async(manager_id, Role.RESEARCHER, task)
    print(f"派活结果: {result}")
    return result


def main() -> None:
    demo_event_bus()
    team = create_research_team()
    run_team_workflow(team, "收集 AI 行业发展历史资料")
    time.sleep(0.2)


if __name__ == "__main__":
    main()
