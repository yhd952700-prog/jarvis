"""E 线 13 状态增量测试。

标注口径：引擎/适配入口/表现映射/API 同步为真实代码路径；
四类真实事件源（Tool/Listening/Paused/Offline）在
test_avatar_state_sources.py 复验（真实发出点）；新事件
（waiting_input/blocked）尚无带 bot_id 的真实生产者，此处经
notify_* 入口与 kernel/push 映射注入，属入口级验证、非生产者集成，
与 SOURCE_STATUS 的 partial 标注一致。前端 store 同步/乱序/重连
在 tests/avatar_state_13states.test.mjs（node 直测 TS 模块）。
"""

from __future__ import annotations

import pytest

from src.avatar_state import (
    MASCOT_IDS,
    AvatarState,
    AvatarStateEngine,
    AvatarEvent,
    AvatarTaskStatus,
    full_presentation_matrix,
    presentation_for,
)
from src.avatar_state.engine import ApplyReason
from src.avatar_state_adapters import (
    apply_kernel_event,
    apply_push_event,
    get_avatar_engine,
    notify_collaboration_ended,
    notify_collaboration_started,
    notify_dependency_blocked,
    notify_dependency_resolved,
    notify_task_queued,
    notify_user_input_received,
    notify_user_input_required,
    reset_avatar_engine,
)

EMP = "emp-1"


class FakeClock:
    def __init__(self, now=1000.0):
        self.now = now

    def __call__(self):
        return self.now


def make_engine(**kwargs):
    return AvatarStateEngine(clock=FakeClock(), **kwargs)


# --------------------------------------------------------------------- #
# waiting_for_input：锁定、显示等待内容、只由解除事件退出
# --------------------------------------------------------------------- #
def test_waiting_for_input_locked_shows_prompt_unlock_only_by_received():
    engine = make_engine()
    engine.emit(EMP, "plan.done", task_id="t1", run_id="r1")
    result = engine.emit(
        EMP, "USER_INPUT_REQUIRED", task_id="t1", run_id="r1",
        payload={"prompt": "选 A 方案还是 B 方案？"},
    )
    assert result.applied
    snap = result.snapshot
    assert snap.state is AvatarState.WAITING_FOR_INPUT
    assert snap.label_zh == "等待输入"
    assert snap.locked is True
    assert snap.detail["prompt"] == "选 A 方案还是 B 方案？"
    assert snap.waiting_tasks[0]["prompt"] == "选 A 方案还是 B 方案？"
    assert result.event.employee_id == EMP
    assert result.event.run_id == "r1"
    assert result.event.to_dict()["employee_id"] == EMP
    # 锁定：其它事件（含 user.cancel）都不退出。
    for blocked_type in ("tool.start", "task.done", "user.cancel",
                         "dependency.blocked", "msg.sent"):
        rejected = engine.emit(EMP, blocked_type, task_id="t1")
        assert not rejected.applied, blocked_type
        assert rejected.reason is ApplyReason.BLOCKED_LOCKED
        assert engine.state(EMP) is AvatarState.WAITING_FOR_INPUT
    # 解除事件退出回 working，详情清空，任务层仍 running。
    unlocked = engine.emit(EMP, "USER_INPUT_RECEIVED", task_id="t1")
    assert unlocked.applied
    assert unlocked.snapshot.state is AvatarState.WORKING
    assert dict(unlocked.snapshot.detail) == {}
    assert unlocked.snapshot.task_states["t1"].status is AvatarTaskStatus.RUNNING


# --------------------------------------------------------------------- #
# blocked：锁定、显示原因+等待对象、只由解除事件退出
# --------------------------------------------------------------------- #
def test_blocked_locked_shows_reason_and_waiting_on():
    engine = make_engine()
    engine.emit(EMP, "plan.done", task_id="t1")
    result = engine.emit(
        EMP, "DEPENDENCY_BLOCKED", task_id="t1", run_id="r9",
        payload={"reason": "等数据接口开通", "waiting_on": "emp-data"},
    )
    snap = result.snapshot
    assert snap.state is AvatarState.BLOCKED
    assert snap.label_zh == "受阻"
    assert snap.locked is True
    assert snap.detail["reason"] == "等数据接口开通"
    assert snap.detail["waiting_on"] == "emp-data"
    assert snap.task_states["t1"].status is AvatarTaskStatus.BLOCKED
    for blocked_type in ("tool.start", "user.cancel", "task.done",
                         "user_input.required"):
        rejected = engine.emit(EMP, blocked_type, task_id="t1")
        assert rejected.reason is ApplyReason.BLOCKED_LOCKED, blocked_type
    unlocked = engine.emit(EMP, "DEPENDENCY_RESOLVED", task_id="t1")
    assert unlocked.applied
    assert unlocked.snapshot.state is AvatarState.WORKING
    assert unlocked.snapshot.task_states["t1"].status is AvatarTaskStatus.RUNNING
    assert unlocked.snapshot.blocked_tasks == ()


def test_blocked_aggregation_single_task_with_other_executable():
    """单任务受阻但有其他可执行任务：员工不标 Blocked，受阻仍可见。"""
    engine = make_engine()
    engine.emit(EMP, "plan.done", task_id="t1")
    engine.emit(EMP, "plan.done", task_id="t2")
    engine.emit(
        EMP, "dependency.blocked", task_id="t1",
        payload={"reason": "等材料", "waiting_on": "Hughes"},
    )
    snap = engine.snapshot(EMP)
    assert snap.state is AvatarState.WORKING  # t2 仍可执行
    assert snap.locked is False
    assert len(snap.blocked_tasks) == 1
    assert snap.blocked_tasks[0]["reason"] == "等材料"
    assert snap.blocked_tasks[0]["waiting_on"] == "Hughes"
    assert snap.task_states["t1"].status is AvatarTaskStatus.BLOCKED
    # 其他任务完成后无可执行任务：员工才显示 Blocked。
    engine.emit(EMP, "task.done", task_id="t2")
    snap = engine.snapshot(EMP)
    assert snap.state is AvatarState.BLOCKED
    assert snap.locked is True


def test_blocked_aggregation_queued_task_counts_executable():
    engine = make_engine()
    engine.emit(EMP, "task.queued", task_id="t-next")
    engine.emit(EMP, "plan.done", task_id="t1")
    engine.emit(EMP, "dependency.blocked", task_id="t1",
                payload={"reason": "x", "waiting_on": "y"})
    snap = engine.snapshot(EMP)
    assert snap.state is not AvatarState.BLOCKED
    assert snap.task_states["t-next"].status is AvatarTaskStatus.QUEUED


# --------------------------------------------------------------------- #
# 任务层独立 + queued 非员工状态
# --------------------------------------------------------------------- #
def test_task_layer_lifecycle_independent_of_employee_state():
    engine = make_engine()
    queued = engine.emit(EMP, "task.queued", task_id="t1", run_id="r1")
    assert queued.applied
    assert queued.snapshot.state is AvatarState.IDLE  # queued 非员工状态
    assert queued.snapshot.task_states["t1"].status is AvatarTaskStatus.QUEUED
    engine.emit(EMP, "task.started", task_id="t1")
    assert engine.snapshot(EMP).task_states["t1"].status is AvatarTaskStatus.RUNNING
    engine.emit(EMP, "task.done", task_id="t1")
    snap = engine.snapshot(EMP)
    assert snap.task_states["t1"].status is AvatarTaskStatus.COMPLETED
    engine.emit(EMP, "task.queued", task_id="t2")
    engine.emit(EMP, "task.cancelled", task_id="t2")
    assert engine.snapshot(EMP).task_states["t2"].status is AvatarTaskStatus.CANCELLED
    engine.emit(EMP, "task.queued", task_id="t3")
    engine.emit(EMP, "task.failed", task_id="t3")
    assert engine.snapshot(EMP).task_states["t3"].status is AvatarTaskStatus.FAILED
    # 任务层序列化
    data = engine.snapshot(EMP).to_dict()
    assert data["task_states"]["t1"]["status"] == "completed"
    assert data["task_states"]["t1"]["employee_id"] == EMP


# --------------------------------------------------------------------- #
# Collaborating = Working 活动类型，非第 14 状态
# --------------------------------------------------------------------- #
def test_collaborating_is_working_activity_not_a_state():
    assert "collaborating" not in {state.value for state in AvatarState}
    assert len(list(AvatarState)) == 13
    engine = make_engine()
    result = engine.emit(
        EMP, "collaboration.started", task_id="t1",
        payload={"collaborators": ["emp-2", "emp-3"], "step": "对齐接口"},
    )
    snap = result.snapshot
    assert snap.state is AvatarState.WORKING
    assert snap.activity["type"] == "collaborating"
    assert list(snap.activity["collaborators"]) == ["emp-2", "emp-3"]
    assert snap.activity["step"] == "对齐接口"
    engine.emit(EMP, "collaboration.step", task_id="t1",
                payload={"collaborators": ["emp-2"], "step": "联调"})
    assert engine.snapshot(EMP).activity["step"] == "联调"
    engine.emit(EMP, "collaboration.ended", task_id="t1")
    snap = engine.snapshot(EMP)
    assert snap.state is AvatarState.WORKING
    assert snap.activity is None


# --------------------------------------------------------------------- #
# 多员工隔离 / 乱序重复过期（新事件同口径）
# --------------------------------------------------------------------- #
def test_multi_employee_isolation_new_states():
    engine = make_engine()
    engine.emit("emp-a", "user_input.required", task_id="t1",
                payload={"prompt": "?"})
    engine.emit("emp-b", "dependency.blocked", task_id="t1",
                payload={"reason": "r", "waiting_on": "w"})
    engine.emit("emp-c", "plan.done", task_id="t1")
    assert engine.state("emp-a") is AvatarState.WAITING_FOR_INPUT
    assert engine.state("emp-b") is AvatarState.BLOCKED
    assert engine.state("emp-c") is AvatarState.WORKING
    engine.emit("emp-a", "user_input.received", task_id="t1")
    assert engine.state("emp-a") is AvatarState.WORKING
    assert engine.state("emp-b") is AvatarState.BLOCKED


def test_new_events_duplicate_stale_expired():
    engine = AvatarStateEngine(clock=FakeClock(), event_ttl_seconds=10)
    event = AvatarEvent(agent_id=EMP, type="USER_INPUT_REQUIRED", seq=5,
                  task_id="t1", run_id="r1", timestamp=1000.0,
                  payload={"prompt": "?"})
    assert engine.apply(event).applied
    duplicate = engine.apply(event)
    assert duplicate.reason is ApplyReason.DUPLICATE
    stale = engine.apply(AvatarEvent(
        agent_id=EMP, type="user_input.received", seq=3, task_id="t1",
        timestamp=1000.0))
    assert stale.reason is ApplyReason.STALE
    assert engine.state(EMP) is AvatarState.WAITING_FOR_INPUT
    expired = engine.apply(AvatarEvent(
        agent_id=EMP, type="user_input.received", seq=9, task_id="t1",
        timestamp=1000.0 - 11))
    assert expired.reason is ApplyReason.EXPIRED
    fresh = engine.apply(AvatarEvent(
        agent_id=EMP, type="user_input.received", seq=9, task_id="t1",
        timestamp=1000.0))
    assert fresh.applied
    assert engine.state(EMP) is AvatarState.WORKING


def test_locked_new_states_do_not_advance_seq_high_water():
    engine = make_engine()
    engine.apply(AvatarEvent(agent_id=EMP, type="dependency.blocked", seq=10,
                       task_id="t1", payload={"reason": "r"}))
    blocked = engine.apply(AvatarEvent(agent_id=EMP, type="tool.start", seq=20,
                                 task_id="t1"))
    assert blocked.reason is ApplyReason.BLOCKED_LOCKED
    unlock = engine.apply(AvatarEvent(agent_id=EMP, type="dependency.resolved",
                                seq=15, task_id="t1"))
    assert unlock.applied


# --------------------------------------------------------------------- #
# 恢复：export/restore 后锁定态/详情/任务层/去重/乱序保持
# --------------------------------------------------------------------- #
def test_export_restore_recovery():
    engine = make_engine()
    engine.emit(EMP, "task.queued", task_id="t-next")
    engine.emit(EMP, "user_input.required", task_id="t1", run_id="r1",
                payload={"prompt": "确认预算？"})
    engine.emit("emp-2", "dependency.blocked", task_id="t9",
                payload={"reason": "等账号", "waiting_on": "Hughes"})
    seen_event = engine.emit("emp-3", "plan.done", task_id="t1").event
    restored = AvatarStateEngine.restore(
        engine.export_state(), clock=FakeClock())
    snap = restored.snapshot(EMP)
    assert snap.state is AvatarState.WAITING_FOR_INPUT
    assert snap.detail["prompt"] == "确认预算？"
    assert snap.task_states["t-next"].status is AvatarTaskStatus.QUEUED
    assert restored.snapshot("emp-2").state is AvatarState.BLOCKED
    assert restored.snapshot("emp-2").detail["waiting_on"] == "Hughes"
    # 恢复后重复事件仍去重、锁定仍只由解除事件退出。
    assert restored.apply(seen_event).reason is ApplyReason.DUPLICATE
    assert restored.emit(EMP, "tool.start", task_id="t1").reason is (
        ApplyReason.BLOCKED_LOCKED)
    assert restored.emit(EMP, "user_input.received", task_id="t1").applied


# --------------------------------------------------------------------- #
# 14 吉祥物 × 13 状态表现映射
# --------------------------------------------------------------------- #
def test_presentation_matrix_14_mascots_13_states():
    matrix = full_presentation_matrix()
    assert list(matrix) == list(MASCOT_IDS)
    assert len(matrix) == 14
    for states in matrix.values():
        assert len(states) == 13
        for state in AvatarState:
            item = states[state.value]
            assert item["badge"]["label_zh"]
            assert item["badge"]["icon"]
            assert item["animation_class"].startswith("mascot-anim-")
            assert item["reduced_motion_class"] == "mascot-static"
            assert item["static_badge"]
    waiting = presentation_for(
        "jarvis-family-01", AvatarState.WAITING_FOR_INPUT,
        detail={"prompt": "选哪个？"})
    assert waiting["waiting_prompt"] == "选哪个？"
    blocked = presentation_for(
        "jarvis-family-14", AvatarState.BLOCKED,
        detail={"reason": "等接口", "waiting_on": "emp-2"})
    assert blocked["blocked_reason"] == "等接口"
    assert blocked["blocked_waiting_on"] == "emp-2"
    collab = presentation_for(
        "jarvis-family-03", AvatarState.WORKING,
        activity={"type": "collaborating"})
    assert collab["activity_badge"]["label_zh"] == "协作中"


# --------------------------------------------------------------------- #
# 适配入口（入口级验证；真实生产者未接，见模块 docstring 标注）
# --------------------------------------------------------------------- #
@pytest.fixture(autouse=True)
def fresh_engine():
    reset_avatar_engine()
    yield
    reset_avatar_engine()


def test_notify_entry_points_new_events():
    assert notify_task_queued(EMP, "t-next") is True
    assert get_avatar_engine().state(EMP) is AvatarState.IDLE
    assert notify_user_input_required(EMP, "确认吗？", task_id="t1") is True
    snap = get_avatar_engine().snapshot(EMP)
    assert snap.state is AvatarState.WAITING_FOR_INPUT
    assert snap.detail["prompt"] == "确认吗？"
    assert notify_user_input_received(EMP, task_id="t1") is True
    assert notify_dependency_blocked(
        EMP, reason="等材料", waiting_on="Hughes", task_id="t1") is True
    # t-next 排队中：单任务受阻不标员工 Blocked。
    snap = get_avatar_engine().snapshot(EMP)
    assert snap.state is not AvatarState.BLOCKED
    assert snap.blocked_tasks[0]["waiting_on"] == "Hughes"
    assert notify_dependency_resolved(EMP, task_id="t1") is True
    assert notify_collaboration_started(
        EMP, collaborators=["emp-2"], step="联调", task_id="t1") is True
    snap = get_avatar_engine().snapshot(EMP)
    assert snap.state is AvatarState.WORKING
    assert snap.activity["type"] == "collaborating"
    assert notify_collaboration_ended(EMP, task_id="t1") is True
    # 无归属绝不猜员工。
    assert notify_user_input_required("", "?", task_id="t1") is False
    assert notify_dependency_blocked(None, task_id="t1") is False


def test_kernel_and_push_mapping_new_events():
    engine = get_avatar_engine()
    assert apply_kernel_event(engine, {
        "type": "USER_INPUT_REQUIRED",
        "data": {"agent_id": EMP, "task_id": "t1", "prompt": "选哪个？"},
    }) is True
    assert engine.snapshot(EMP).detail["prompt"] == "选哪个？"
    assert apply_kernel_event(engine, {
        "type": "USER_INPUT_RECEIVED",
        "data": {"agent_id": EMP, "task_id": "t1"},
    }) is True
    assert apply_push_event(engine, {
        "type": "task.lifecycle",
        "data": {"bot_id": EMP, "task_id": "t1", "event": "blocked",
                 "reason": "等接口", "waiting_on": "emp-2"},
    }) is True
    snap = engine.snapshot(EMP)
    assert snap.state is AvatarState.BLOCKED
    assert snap.detail["waiting_on"] == "emp-2"
    assert apply_push_event(engine, {
        "type": "task.lifecycle",
        "data": {"bot_id": EMP, "task_id": "t1", "event": "unblocked"},
    }) is True
    assert engine.state(EMP) is AvatarState.WORKING
    # 无 bot_id 的新事件丢弃，不猜员工。
    assert apply_push_event(engine, {
        "type": "task.lifecycle",
        "data": {"task_id": "t2", "event": "waiting_input"},
    }) is False
