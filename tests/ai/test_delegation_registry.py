"""序6 Orchestrator 收敛：委派登记唯一面负测（跨 Space/环/深度 fail-closed）。"""

from __future__ import annotations

import pytest

from src.ai.delegation_registry import (
    MAX_DELEGATION_DEPTH,
    DelegationRegistry,
    DelegationRejected,
)
from src.ai.goal_task_graph import GoalDefinition, GoalTaskGraph, TaskNode
from src.ai.orchestration import TeamOrchestrator


def _reg() -> DelegationRegistry:
    return DelegationRegistry()


def test_register_finish_attribution_and_recent():
    reg = _reg()
    rec = reg.register(
        parent_agent_id="lead", child_agent_id="bot-a",
        space_id="space-1", child_space_id="space-1",
        goal="查竞品", task_id="t1",
    )
    assert rec.depth == 1 and rec.status == "active"
    assert [r.delegation_id for r in reg.list_active(space_id="space-1")] == [rec.delegation_id]
    assert reg.list_active(space_id="space-2") == []
    reg.finish(rec.delegation_id, status="completed")
    assert reg.list_active() == []
    attr = reg.attribution(rec.delegation_id)
    assert attr["child_agent_id"] == "bot-a" and attr["space_id"] == "space-1"
    assert attr["status"] == "completed"


def test_cross_space_child_rejected_fail_closed():
    reg = _reg()
    with pytest.raises(DelegationRejected, match="跨 Space"):
        reg.register(parent_agent_id="lead", child_agent_id="bot-b",
                     space_id="space-1", child_space_id="space-2")
    assert reg.list_active() == []


def test_cross_space_parent_rejected_fail_closed():
    reg = _reg()
    with pytest.raises(DelegationRejected, match="跨 Space"):
        reg.register(parent_agent_id="lead", child_agent_id="bot-a",
                     space_id="space-1", parent_space_id="space-2",
                     child_space_id="space-1")


def test_cycle_and_self_delegation_rejected():
    reg = _reg()
    with pytest.raises(DelegationRejected, match="环"):
        reg.register(parent_agent_id="bot-b", child_agent_id="lead",
                     space_id="space-1", chain=("lead", "bot-a", "bot-b"))
    with pytest.raises(DelegationRejected, match="环"):
        reg.register(parent_agent_id="lead", child_agent_id="lead", space_id="space-1")


def test_depth_cap_rejected():
    reg = _reg()
    chain = tuple(f"agent-{i}" for i in range(MAX_DELEGATION_DEPTH))
    with pytest.raises(DelegationRejected, match="深度"):
        reg.register(parent_agent_id=chain[-1], child_agent_id="bot-deep",
                     space_id="space-1", chain=chain)


def test_spawn_paused_rejected():
    reg = _reg()
    reg.set_spawn_paused(True)
    with pytest.raises(DelegationRejected, match="暂停"):
        reg.register(parent_agent_id="lead", child_agent_id="bot-a", space_id="space-1")
    reg.set_spawn_paused(False)
    reg.register(parent_agent_id="lead", child_agent_id="bot-a", space_id="space-1")


def test_recent_bounded_fifo():
    reg = DelegationRegistry(recent_cap=3)
    for i in range(5):
        rec = reg.register(parent_agent_id="lead", child_agent_id=f"bot-{i}",
                           space_id="space-1")
        reg.finish(rec.delegation_id, status="completed")
    assert len(reg.list_recent()) == 3


def _graph():
    graph = GoalTaskGraph(
        provider=object(),
        goal=GoalDefinition(id="goal_t", description="目标"),
        enable_observability=False,
    )
    graph._store_tasks("goal_t", [TaskNode(id="t1", description="查竞品",
                                           task_type="research")])
    return graph


def test_orchestrator_cross_space_member_never_runs():
    calls = []

    def runner(bot_id, brief, *, idempotency_key):
        calls.append(bot_id)
        return "ok"

    members = [{"id": "bot-x", "name": "外人", "job": "市场调研",
                "order_index": 0, "space_id": "space-2"}]
    orch = TeamOrchestrator(_graph(), members, runner, space_id="space-1",
                            delegation_registry=_reg())
    result = orch.run("goal_t", task_timeout_seconds=30)
    assert result["status"] == "failed"
    assert "bot-x" not in calls  # 跨 Space 成员绝不执行（汇总的 lead 调用除外）
    assert "跨 Space" in (result["items"][0]["error"] or "")


def test_orchestrator_registers_delegation_with_member_space():
    reg = _reg()

    def runner(bot_id, brief, *, idempotency_key):
        return "汇总" if bot_id == "jarvis" else "成果"

    members = [{"id": "bot-a", "name": "调研员", "job": "市场调研",
                "order_index": 0, "space_id": "space-1"}]
    orch = TeamOrchestrator(_graph(), members, runner, space_id="space-1",
                            delegation_registry=reg)
    result = orch.run("goal_t", task_timeout_seconds=30)
    assert result["status"] == "completed"
    recent = reg.list_recent()
    assert len(recent) == 1
    assert recent[0].parent_agent_id == "jarvis"
    assert recent[0].child_agent_id == "bot-a"
    assert recent[0].space_id == "space-1" and recent[0].status == "completed"


def test_nested_orchestration_cycle_rejected_via_chain():
    """成员在执行中反手把活派回 Lead：链上下文使环检测生效，不无限互调。"""
    reg = _reg()
    inner_errors = []
    entered = []

    def runner(bot_id, brief, *, idempotency_key):
        if bot_id == "bot-a" and not entered:
            entered.append(True)
            members = [{"id": "jarvis", "name": "贾维斯", "job": "市场调研",
                        "order_index": 0, "space_id": "space-1"}]
            inner = TeamOrchestrator(_graph(), members, runner,
                                     lead_id="bot-a", space_id="space-1",
                                     delegation_registry=reg)
            inner_result = inner.run("goal_t", task_timeout_seconds=30)
            inner_errors.append(inner_result["items"][0]["error"] or "")
            return "外层成果"
        return "汇总"

    members = [{"id": "bot-a", "name": "调研员", "job": "市场调研",
                "order_index": 0, "space_id": "space-1"}]
    orch = TeamOrchestrator(_graph(), members, runner, space_id="space-1",
                            delegation_registry=reg)
    result = orch.run("goal_t", task_timeout_seconds=30)
    assert result["status"] == "completed"
    assert inner_errors and "环" in inner_errors[0]
