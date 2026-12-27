"""吉祥物 13 状态真实生产者补齐（mascot-producers）。

覆盖此前无生产者/只进不出的状态路：
- kernel goal 派工：thinking(execution_started)->planning
  (goal_decomposed)->working(plan_created)->queued(任务层)->
  thinking(task_started)->tool_running(action_started)->
  completed(task/execution 终态)，带 employee_id/task_id/run_id/seq；
- 无 pinned 合成占位不归属（丢弃计数，不冒充员工）；
- kernel 失败 -> error 锁定，用户中止 -> idle，waiting 锁定不被
  cancel 解除；
- workflow 审批决定/过期解除 awaiting_approval（delegate/human
  inputs 归属），无归属不猜；
- 员工创建/归档/恢复/删除 -> idle/offline/idle/offline；
- 乱序/重复/过期事件不回退状态（引擎既有规则在新生产者事件上）。
"""

from __future__ import annotations

from types import SimpleNamespace

import pytest

from src.avatar_state import AvatarState
from src.avatar_state_adapters import (
    apply_kernel_event,
    get_adapter_stats,
    get_avatar_engine,
    reset_avatar_engine,
)


@pytest.fixture(autouse=True)
def fresh_engine():
    reset_avatar_engine()
    yield
    reset_avatar_engine()


def _state(agent_id):
    return get_avatar_engine().snapshot(agent_id).state


@pytest.fixture
def kernel_bus():
    """把真实 EventBus 事件喂适配层（与网关 attach 同路），测后退订。"""
    from src.kernels.event import EventScope, get_event_bus

    bus = get_event_bus()
    seen = []

    def handler(event):
        seen.append(event)
        apply_kernel_event(get_avatar_engine(), event)

    sub = bus.subscribe("*", handler, scope=EventScope.L7)
    yield seen
    bus.unsubscribe(sub)


def _engine(executor, monkeypatch):
    import src.kernels.execution as ex

    monkeypatch.setattr(
        ex, "check_capability_scope",
        lambda *a, **k: SimpleNamespace(allowed=True, reason="test"))
    return ex.ExecutionEngine(scope="L1", capability_executor=executor)


def _one_task_decomposer(engine, goal_id="g1"):
    from src.kernels.execution import Task

    def decompose(goal):
        return [Task(id="t1", goal_id=goal.id, name="do-thing",
                     description="do", capability_id="fake_cap",
                     inputs={})]

    engine.decomposer.decompose = decompose


def test_kernel_goal_full_chain_planning_tool_completed(
        kernel_bus, monkeypatch):
    from src.kernels.execution import Goal

    during = {}

    def executor(capability_id, inputs):
        during["state"] = _state("bot-1")
        return {"success": True, "status": "executed"}

    engine = _engine(executor, monkeypatch)
    # 真 GoalDecomposer（goal_decomposed=planning 生产者），不替身
    goal = Goal(id="g1", natural_language="calculate the total",
                correlation_id="run-1")
    engine.execute_goal(goal, pinned_agent="emp-stable",
                        avatar_agent_id="bot-1")
    types = [e.type for e in kernel_bus]
    for expected in ("execution_started", "goal_decomposed",
                     "plan_created", "task_queued", "task_started",
                     "action_started", "action_completed",
                     "task_completed", "execution_completed"):
        assert expected in types, types
    # 顺序：thinking -> planning -> working -> queued -> tool
    assert types.index("execution_started") < types.index("goal_decomposed")
    assert types.index("goal_decomposed") < types.index("plan_created")
    assert types.index("plan_created") < types.index("task_queued")
    assert types.index("task_queued") < types.index("action_started")
    assert during["state"] is AvatarState.TOOL_RUNNING
    snap = get_avatar_engine().snapshot("bot-1")
    assert snap.state is AvatarState.COMPLETED
    assert snap.task_states
    assert all(t.status.value == "completed"
               for t in snap.task_states.values())
    assert all(t.run_id == "run-1" for t in snap.task_states.values())
    assert snap.last_seq > 0
    # 归属是确证 bot.id，不是 pinned stable id
    assert _state("emp-stable") is AvatarState.IDLE
    assert get_avatar_engine().snapshot("emp-stable").last_event_id is None


def test_kernel_goal_without_pinned_unattributed_dropped(
        kernel_bus, monkeypatch):
    from src.kernels.execution import Goal

    engine = _engine(
        lambda c, i: {"success": True, "status": "executed"}, monkeypatch)
    _one_task_decomposer(engine)
    before = get_adapter_stats()["dropped_unattributed"]
    engine.execute_goal(Goal(id="g2", natural_language="x",
                             correlation_id="run-2"))
    # 合成占位 agent 不归属：事件全丢弃计数，无员工被冒充
    assert get_adapter_stats()["dropped_unattributed"] > before
    for event in kernel_bus:
        assert "agent_id" not in (event.data or {})


def test_kernel_failure_error_locked_then_cancel_idle(
        kernel_bus, monkeypatch):
    from src.kernels.execution import Goal

    def executor(capability_id, inputs):
        return {"success": False, "error": "boom"}

    engine = _engine(executor, monkeypatch)
    _one_task_decomposer(engine)
    engine.execute_goal(
        Goal(id="g3", natural_language="x", correlation_id="run-3"),
        pinned_agent="bot-err", avatar_agent_id="bot-err")
    assert _state("bot-err") is AvatarState.ERROR
    assert get_avatar_engine().snapshot("bot-err").locked
    # 普通 working 事件不能解 error 锁定
    apply_kernel_event(get_avatar_engine(), {
        "type": "plan_created",
        "data": {"agent_id": "bot-err", "goal_id": "g3"}})
    # 员工级 working 不能盖掉任务级 error 锁定聚合
    assert _state("bot-err") is AvatarState.ERROR
    # 用户中止（execution_cancelled）是解决事件 -> idle
    assert apply_kernel_event(get_avatar_engine(), {
        "type": "execution_cancelled",
        "data": {"agent_id": "bot-err", "goal_id": "g3",
                 "run_id": "run-3"}}) is True
    assert _state("bot-err") is AvatarState.IDLE


def test_cancel_does_not_unlock_waiting_or_blocked():
    engine = get_avatar_engine()
    engine.emit("bot-w", "user_input.required", task_id="t-w",
                payload={"prompt": "几点？"})
    assert _state("bot-w") is AvatarState.WAITING_FOR_INPUT
    apply_kernel_event(engine, {
        "type": "execution_cancelled",
        "data": {"agent_id": "bot-w", "goal_id": "g"}})
    assert _state("bot-w") is AvatarState.WAITING_FOR_INPUT
    engine.emit("bot-b", "dependency.blocked", task_id="t-b",
                payload={"reason": "缺名单", "waiting_on": "Hughes"})
    apply_kernel_event(engine, {
        "type": "execution_cancelled",
        "data": {"agent_id": "bot-b", "goal_id": "g"}})
    assert _state("bot-b") is AvatarState.BLOCKED


def test_workflow_approval_decided_unlocks_awaiting():
    engine = get_avatar_engine()
    # delegate pending（approval.changed 带 bot_id）进 awaiting
    from src.avatar_state_adapters import apply_push_event

    assert apply_push_event(engine, {
        "type": "approval.changed",
        "data": {"approval_id": "ap1", "operation": "team.subtask",
                 "status": "pending", "bot_id": "bot-d"}})
    assert _state("bot-d") is AvatarState.AWAITING_APPROVAL
    # 决定 approved -> granted -> working（解除锁定）
    assert apply_kernel_event(engine, {
        "type": "workflow.approval.decided",
        "data": {"approval_id": "ap1", "decision": "approved",
                 "agent_id": "bot-d", "run_id": "run-ap1"}})
    assert _state("bot-d") is AvatarState.WORKING
    # rejected -> idle；expired -> idle
    engine.emit("bot-d", "approval.requested")
    assert apply_kernel_event(engine, {
        "type": "workflow.approval.decided",
        "data": {"approval_id": "ap2", "decision": "rejected",
                 "agent_id": "bot-d"}})
    assert _state("bot-d") is AvatarState.IDLE
    engine.emit("bot-d", "approval.requested")
    assert apply_kernel_event(engine, {
        "type": "workflow.approval.expired",
        "data": {"approval_id": "ap3", "agent_id": "bot-d"}})
    assert _state("bot-d") is AvatarState.IDLE
    # 无归属决定不猜：丢弃计数，状态不变
    engine.emit("bot-d", "approval.requested")
    before = get_adapter_stats()["dropped_unattributed"]
    assert apply_kernel_event(engine, {
        "type": "workflow.approval.decided",
        "data": {"approval_id": "ap4", "decision": "approved"}}) is False
    assert get_adapter_stats()["dropped_unattributed"] == before + 1
    assert _state("bot-d") is AvatarState.AWAITING_APPROVAL


def test_workflow_engine_decision_emits_attributed_event(tmp_path,
                                                         monkeypatch):
    """真实 workflow 引擎决定路径发带归属的 decided 事件。"""
    monkeypatch.setenv("JARVIS_DATA_DIR", str(tmp_path))
    from src.gateway.decision_approval import create_decision_approval
    from src.kernels.event import EventScope, get_event_bus
    from src.workflow.engine import WorkflowRuntime
    from src.workflow.store import get_workflow_store

    bus = get_event_bus()
    seen = []

    def handler(event):
        seen.append(event)
        apply_kernel_event(get_avatar_engine(), event)

    sub = bus.subscribe("*", handler, scope=EventScope.L7)
    try:
        created = create_decision_approval(
            title="分派", operation="team.subtask", reason="r",
            submitted_by="owner-1", owner_account_id="owner-1",
            extra_inputs={"from_bot": "bot-delegate", "to_bot": "bot-x",
                          "subtask_title": "活"})
        # pending 进 awaiting（模拟 a2b delegate 的 approval.changed）
        get_avatar_engine().emit("bot-delegate", "approval.requested")
        assert _state("bot-delegate") is AvatarState.AWAITING_APPROVAL
        engine = WorkflowRuntime(store=get_workflow_store())
        engine.apply_approval_decision(
            created["approval_id"], decision="approved",
            decided_by="owner-1")
    finally:
        bus.unsubscribe(sub)
    decided = [e for e in seen if e.type == "workflow.approval.decided"]
    assert len(decided) == 1
    assert decided[0].data["agent_id"] == "bot-delegate"
    assert decided[0].data["decision"] == "approved"
    assert _state("bot-delegate") is AvatarState.WORKING


def test_bot_lifecycle_create_archive_restore_delete(tmp_path,
                                                      monkeypatch):
    monkeypatch.setenv("JARVIS_DATA_DIR", str(tmp_path))
    from fastapi import FastAPI
    from fastapi.testclient import TestClient

    from src.gateway import workbench as wb
    from src.gateway.account_context import (
        AccountContext,
        require_account_principal,
        require_write_account_principal,
    )

    app = FastAPI()
    app.include_router(wb.router)
    from src.kernels.identity._accounts import AccountNode

    ctx = AccountContext(
        principal="owner-1",
        node=AccountNode(principal="owner-1", parent_id=None, depth=0,
                         root_id="owner-1"),
        subtree=("owner-1",))
    app.dependency_overrides[require_account_principal] = lambda: ctx
    app.dependency_overrides[require_write_account_principal] = lambda: ctx
    client = TestClient(app)
    created = client.post("/v1/workbench/bots", json={
        "name": "生命周期员", "sentence": "做事"})
    assert created.status_code in (200, 201), created.text
    bot_id = created.json()["bot"]["id"]
    assert _state(bot_id) is AvatarState.IDLE
    assert get_avatar_engine().snapshot(bot_id).last_event_id
    archived = client.post(f"/v1/workbench/bots/{bot_id}/archive",
                           json={"confirm": True,
                                 "data_handling": "retain"})
    assert archived.status_code == 200, archived.text
    assert _state(bot_id) is AvatarState.OFFLINE
    restored = client.post(f"/v1/workbench/bots/{bot_id}/restore")
    assert restored.status_code == 200, restored.text
    assert _state(bot_id) is AvatarState.IDLE
    deleted = client.delete(f"/v1/workbench/bots/{bot_id}")
    assert deleted.status_code == 200, deleted.text
    assert _state(bot_id) is AvatarState.OFFLINE


def test_out_of_order_duplicate_expired_do_not_regress():
    engine = get_avatar_engine()
    from src.avatar_state import AvatarEvent

    first = engine.emit("bot-s", "plan.started", task_id="t1")
    seq = first.event.seq
    # 重复 event_id 丢弃
    dup = engine.apply(AvatarEvent(agent_id="bot-s", type="task.done",
                             event_id=first.event.event_id, task_id="t1"))
    assert not dup.applied
    assert _state("bot-s") is AvatarState.PLANNING
    # 乱序旧 seq 丢弃
    stale = engine.apply(AvatarEvent(agent_id="bot-s", type="task.done",
                               seq=max(1, seq - 1) if seq > 1 else 1,
                               task_id="t1"))
    if seq > 1:
        assert not stale.applied
        assert _state("bot-s") is AvatarState.PLANNING
    # 新事件正常推进
    engine.emit("bot-s", "plan.done", task_id="t1")
    assert _state("bot-s") is AvatarState.WORKING
