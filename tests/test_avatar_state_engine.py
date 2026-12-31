"""E 线 13 状态事件核心引擎测试（原 11 状态 SPEC §3 + 13 状态增量）。

覆盖：事件映射全表、锁定/解除、乱序/重复/过期、多员工独立、
多任务优先级聚合、completed 瞬态逻辑时钟、快照、订阅回调。
"""

import sys
import threading
import uuid
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from avatar_state import (  # noqa: E402
    EVENT_STATE_MAP,
    LOCKED_STATES,
    PRIORITY_ORDER,
    STATE_LABELS_ZH,
    UNLOCK_EVENTS,
    ApplyReason,
    AvatarState,
    AvatarStateEngine,
    AvatarEvent,
)

AGENT = "agent-1"
TASK = {"task_id": "task-1"}


class FakeClock:
    def __init__(self, now=1000.0):
        self.now = now

    def __call__(self):
        return self.now

    def advance(self, seconds):
        self.now += seconds


def make_engine(**kwargs):
    clock = FakeClock()
    return AvatarStateEngine(clock=clock, **kwargs), clock


# ---------------------------------------------------------------------- #
# 枚举 / 标签 / 优先级定版
# ---------------------------------------------------------------------- #
def test_thirteen_states_labels_and_priority_order():
    assert [s.value for s in AvatarState] == [
        "idle", "listening", "thinking", "planning", "working",
        "tool_running", "awaiting_approval", "completed", "error",
        "paused", "offline", "waiting_for_input", "blocked",
    ]
    assert set(STATE_LABELS_ZH) == set(AvatarState)
    assert all(STATE_LABELS_ZH[s] for s in AvatarState)
    assert [s.value for s in PRIORITY_ORDER] == [
        "awaiting_approval", "waiting_for_input", "error", "paused",
        "offline", "blocked", "tool_running",
        "working", "planning", "thinking", "listening", "completed", "idle",
    ]
    assert LOCKED_STATES == {
        AvatarState.AWAITING_APPROVAL,
        AvatarState.ERROR,
        AvatarState.PAUSED,
        AvatarState.WAITING_FOR_INPUT,
        AvatarState.BLOCKED,
    }
    assert UNLOCK_EVENTS[AvatarState.WAITING_FOR_INPUT] == {
        "user_input.received"
    }
    assert UNLOCK_EVENTS[AvatarState.BLOCKED] == {"dependency.resolved"}
    assert UNLOCK_EVENTS[AvatarState.PAUSED] == {"agent.resumed"}


# ---------------------------------------------------------------------- #
# 事件映射全表
# ---------------------------------------------------------------------- #
MAPPING_CASES = [
    # (前置事件[(type, kwargs)], 事件, kwargs, 期望状态)
    ([], "session.open", {}, "listening"),
    ([], "user.activity", {}, "listening"),
    ([], "msg.sent", TASK, "thinking"),
    ([], "task.accepted", TASK, "thinking"),
    ([], "plan.started", TASK, "planning"),
    ([], "plan.done", TASK, "working"),
    ([], "tool.start", TASK, "tool_running"),
    ([], "tool.end", TASK, "working"),
    ([], "tool.end", {**TASK, "payload": {"has_active_task": False}}, "idle"),
    ([], "tool.end", {}, "idle"),  # 员工级且无活跃任务
    ([], "approval.requested", TASK, "awaiting_approval"),
    ([("approval.requested", TASK)], "approval.granted", TASK, "working"),
    ([("approval.requested", TASK)], "approval.rejected", TASK, "idle"),
    (
        [("approval.requested", TASK)],
        "approval.rejected",
        {**TASK, "payload": {"task_failed": True}},
        "error",
    ),
    ([], "task.done", TASK, "completed"),
    ([("task.done", TASK)], "idle.timeout", TASK, "idle"),
    ([], "task.failed", TASK, "error"),
    ([], "tool.error", TASK, "error"),
    ([], "agent.paused", {}, "paused"),
    ([("agent.paused", {})], "agent.resumed", {}, "idle"),
    ([], "connection.lost", {}, "offline"),
    ([], "process.exit", {}, "offline"),
    ([("connection.lost", {})], "connection.restored", {}, "idle"),
    ([("task.failed", TASK)], "user.ack", TASK, "idle"),
    ([("task.failed", TASK)], "user.retry", TASK, "thinking"),
    ([("task.failed", TASK)], "user.cancel", TASK, "idle"),
    ([("approval.requested", TASK)], "user.cancel", TASK, "idle"),
    # 13 状态增量
    ([], "user_input.required", TASK, "waiting_for_input"),
    ([("user_input.required", TASK)], "user_input.received", TASK, "working"),
    ([], "dependency.blocked", TASK, "blocked"),
    ([("dependency.blocked", TASK)], "dependency.resolved", TASK, "working"),
    ([], "task.queued", TASK, "idle"),  # queued 非员工状态
    ([], "task.started", TASK, "thinking"),
    ([], "task.cancelled", TASK, "idle"),
    ([], "collaboration.started", TASK, "working"),
    ([("collaboration.started", TASK)], "collaboration.step", TASK, "working"),
    ([("collaboration.started", TASK)], "collaboration.ended", TASK, "working"),
]


@pytest.mark.parametrize("setup,event_type,kwargs,expected", MAPPING_CASES)
def test_event_mapping_table(setup, event_type, kwargs, expected):
    engine, _ = make_engine()
    for setup_type, setup_kwargs in setup:
        assert engine.emit(AGENT, setup_type, **setup_kwargs).applied
    result = engine.emit(AGENT, event_type, **kwargs)
    assert result.applied, result
    assert result.snapshot.state.value == expected
    assert result.snapshot.label_zh == STATE_LABELS_ZH[result.snapshot.state]
    assert result.snapshot.locked is (
        result.snapshot.state in LOCKED_STATES
    )


def test_mapping_table_covers_every_spec_event():
    assert set(EVENT_STATE_MAP) == {
        "session.open", "user.activity", "msg.sent", "task.accepted",
        "plan.started", "plan.done", "tool.start", "tool.end",
        "approval.requested", "approval.granted", "approval.rejected",
        "task.done", "idle.timeout", "task.failed", "tool.error",
        "agent.paused", "agent.resumed", "connection.lost", "process.exit",
        "connection.restored", "user.ack", "user.cancel", "user.retry",
        "user_input.required", "user_input.received",
        "dependency.blocked", "dependency.resolved",
        "task.queued", "task.started", "task.cancelled",
        "collaboration.started", "collaboration.step",
        "collaboration.ended",
    }
    covered = {case[1] for case in MAPPING_CASES}
    assert covered == set(EVENT_STATE_MAP)


# ---------------------------------------------------------------------- #
# 锁定与解除
# ---------------------------------------------------------------------- #
@pytest.mark.parametrize(
    "blocked_type",
    ["msg.sent", "tool.start", "task.done", "plan.started", "task.failed"],
)
def test_awaiting_approval_locked_until_unlock(blocked_type):
    engine, _ = make_engine()
    engine.emit(AGENT, "approval.requested", **TASK)
    result = engine.emit(AGENT, blocked_type, **TASK)
    assert not result.applied
    assert result.reason is ApplyReason.BLOCKED_LOCKED
    assert engine.state(AGENT) is AvatarState.AWAITING_APPROVAL
    assert engine.snapshot(AGENT).locked is True


@pytest.mark.parametrize(
    "unlock_type,expected",
    [
        ("approval.granted", "working"),
        ("approval.rejected", "idle"),
        ("user.cancel", "idle"),
    ],
)
def test_awaiting_approval_unlock_events(unlock_type, expected):
    engine, _ = make_engine()
    engine.emit(AGENT, "approval.requested", **TASK)
    result = engine.emit(AGENT, unlock_type, **TASK)
    assert result.applied
    assert result.snapshot.state.value == expected


@pytest.mark.parametrize(
    "blocked_type", ["tool.start", "task.done", "approval.requested", "msg.sent"]
)
def test_error_locked_until_unlock(blocked_type):
    engine, _ = make_engine()
    engine.emit(AGENT, "task.failed", **TASK)
    result = engine.emit(AGENT, blocked_type, **TASK)
    assert not result.applied
    assert result.reason is ApplyReason.BLOCKED_LOCKED
    assert engine.state(AGENT) is AvatarState.ERROR


@pytest.mark.parametrize(
    "unlock_type,expected",
    [("user.ack", "idle"), ("user.retry", "thinking"), ("user.cancel", "idle")],
)
def test_error_unlock_events(unlock_type, expected):
    engine, _ = make_engine()
    engine.emit(AGENT, "tool.error", **TASK)
    result = engine.emit(AGENT, unlock_type, **TASK)
    assert result.applied
    assert result.snapshot.state.value == expected


@pytest.mark.parametrize(
    "event_type,kwargs",
    [
        ("session.open", {}),
        ("msg.sent", TASK),
        ("tool.start", TASK),
        ("connection.lost", {}),
        ("approval.requested", TASK),
        ("user.ack", {}),
        ("user.cancel", {}),
    ],
)
def test_paused_locks_everything_except_resumed(event_type, kwargs):
    engine, _ = make_engine()
    engine.emit(AGENT, "agent.paused")
    result = engine.emit(AGENT, event_type, **kwargs)
    assert not result.applied
    assert result.reason is ApplyReason.BLOCKED_LOCKED
    assert engine.state(AGENT) is AvatarState.PAUSED
    assert engine.emit(AGENT, "agent.resumed").applied
    assert engine.state(AGENT) is AvatarState.IDLE


def test_locked_task_does_not_block_other_task_but_stays_visible():
    engine, _ = make_engine()
    engine.emit(AGENT, "task.failed", task_id="task-1")
    result = engine.emit(AGENT, "tool.start", task_id="task-2")
    assert result.applied
    # error 优先级高于 tool_running，对外仍显示 error。
    assert result.snapshot.state is AvatarState.ERROR
    assert result.snapshot.tasks["task-2"] is AvatarState.TOOL_RUNNING


# ---------------------------------------------------------------------- #
# 乱序 / 重复 / 过期 / 未知
# ---------------------------------------------------------------------- #
def test_duplicate_event_id_is_idempotent():
    engine, _ = make_engine()
    seen = []
    engine.subscribe(lambda snap, event: seen.append(snap.state))
    event = AvatarEvent(agent_id=AGENT, type="tool.start", task_id="task-1")
    first = engine.apply(event)
    second = engine.apply(event)
    assert first.applied
    assert not second.applied
    assert second.reason is ApplyReason.DUPLICATE
    assert engine.state(AGENT) is AvatarState.TOOL_RUNNING
    assert seen == [AvatarState.TOOL_RUNNING]  # 只通知一次


def test_stale_and_out_of_order_seq_dropped():
    engine, _ = make_engine()
    assert engine.apply(
        AvatarEvent(agent_id=AGENT, type="plan.done", seq=5, task_id="task-1")
    ).applied
    stale = engine.apply(
        AvatarEvent(agent_id=AGENT, type="msg.sent", seq=3, task_id="task-1")
    )
    assert not stale.applied and stale.reason is ApplyReason.STALE
    equal = engine.apply(
        AvatarEvent(agent_id=AGENT, type="msg.sent", seq=5, task_id="task-1")
    )
    assert not equal.applied and equal.reason is ApplyReason.STALE
    assert engine.state(AGENT) is AvatarState.WORKING


def test_blocked_event_does_not_advance_seq_high_water():
    engine, _ = make_engine()
    engine.apply(
        AvatarEvent(agent_id=AGENT, type="approval.requested", seq=10, task_id="t")
    )
    blocked = engine.apply(
        AvatarEvent(agent_id=AGENT, type="tool.start", seq=20, task_id="t")
    )
    assert blocked.reason is ApplyReason.BLOCKED_LOCKED
    # 解除事件 seq 介于其间（乱序到达）仍可生效。
    unlock = engine.apply(
        AvatarEvent(agent_id=AGENT, type="approval.granted", seq=15, task_id="t")
    )
    assert unlock.applied
    assert engine.state(AGENT) is AvatarState.WORKING


def test_expired_event_by_timestamp_dropped():
    engine, clock = make_engine(event_ttl_seconds=10)
    old = AvatarEvent(
        agent_id=AGENT, type="tool.start", seq=1,
        timestamp=clock.now - 11, task_id="task-1",
    )
    result = engine.apply(old)
    assert not result.applied and result.reason is ApplyReason.EXPIRED
    assert engine.snapshot_all() == {}
    fresh = engine.emit(AGENT, "tool.start", task_id="task-1")
    assert fresh.applied


def test_unknown_event_type_ignored():
    engine, _ = make_engine()
    result = engine.emit(AGENT, "future.event")
    assert not result.applied
    assert result.reason is ApplyReason.UNKNOWN_TYPE
    assert engine.snapshot_all() == {}


# ---------------------------------------------------------------------- #
# AvatarEvent 实体与全局 seq
# ---------------------------------------------------------------------- #
def test_emit_assigns_uuid_global_seq_and_server_timestamp():
    engine, clock = make_engine()
    r1 = engine.emit(AGENT, "msg.sent", task_id="t1", session_id="s1",
                     payload={"text": "hi"})
    r2 = engine.emit("agent-2", "session.open")
    r3 = engine.emit(AGENT, "plan.started", task_id="t1")
    assert [r.event.seq for r in (r1, r2, r3)] == [1, 2, 3]  # 全局单调
    for result in (r1, r2, r3):
        uuid.UUID(result.event.event_id)  # 合法 UUID
        assert result.event.timestamp == clock.now
    assert r1.event.task_id == "t1"
    assert r1.event.session_id == "s1"
    assert r1.event.payload["text"] == "hi"
    assert r1.event.to_dict()["type"] == "msg.sent"


def test_external_seq_advances_global_counter():
    engine, _ = make_engine()
    engine.apply(AvatarEvent(agent_id=AGENT, type="msg.sent", seq=41, task_id="t"))
    assert engine.emit(AGENT, "plan.started", task_id="t").event.seq == 42


def test_event_validation():
    with pytest.raises(ValueError):
        AvatarEvent(agent_id="", type="msg.sent")
    with pytest.raises(ValueError):
        AvatarEvent(agent_id=AGENT, type="")
    with pytest.raises(ValueError):
        AvatarEvent(agent_id=AGENT, type="msg.sent", event_id="not-a-uuid")
    with pytest.raises(ValueError):
        AvatarEvent(agent_id=AGENT, type="msg.sent", seq=-1)


def test_concurrent_emit_seq_unique():
    engine, _ = make_engine()
    seqs = []
    lock = threading.Lock()

    def worker(index):
        for _ in range(25):
            result = engine.emit(
                AGENT, "user.activity", session_id="s%d" % index
            )
            with lock:
                seqs.append(result.event.seq)

    threads = [threading.Thread(target=worker, args=(i,)) for i in range(8)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    assert sorted(seqs) == list(range(1, 201))


# ---------------------------------------------------------------------- #
# 多员工独立 / 多任务优先级聚合
# ---------------------------------------------------------------------- #
def test_agents_are_independent():
    engine, _ = make_engine()
    engine.emit("agent-a", "tool.start", task_id="t1")
    engine.emit("agent-b", "agent.paused")
    engine.emit("agent-a", "tool.end", task_id="t1")
    assert engine.state("agent-a") is AvatarState.WORKING
    assert engine.state("agent-b") is AvatarState.PAUSED
    # a 的 seq 高水位不影响 b 的独立事件流。
    assert engine.emit("agent-b", "agent.resumed").applied
    assert engine.state("agent-b") is AvatarState.IDLE


def test_multi_task_priority_aggregation():
    engine, _ = make_engine()
    engine.emit(AGENT, "plan.done", task_id="t1")          # working
    engine.emit(AGENT, "tool.start", task_id="t2")         # tool_running
    assert engine.state(AGENT) is AvatarState.TOOL_RUNNING
    engine.emit(AGENT, "task.done", task_id="t2")          # completed
    assert engine.state(AGENT) is AvatarState.WORKING      # working > completed
    engine.emit(AGENT, "approval.requested", task_id="t1")
    assert engine.state(AGENT) is AvatarState.AWAITING_APPROVAL
    engine.emit(AGENT, "task.failed", task_id="t2")        # error
    # awaiting_approval > error
    assert engine.state(AGENT) is AvatarState.AWAITING_APPROVAL
    engine.emit(AGENT, "approval.granted", task_id="t1")   # working
    assert engine.state(AGENT) is AvatarState.ERROR
    engine.emit(AGENT, "user.ack", task_id="t2")           # idle
    assert engine.state(AGENT) is AvatarState.WORKING


def test_offline_outranks_working_and_restore_reveals_task():
    engine, _ = make_engine()
    engine.emit(AGENT, "plan.done", task_id="t1")
    engine.emit(AGENT, "connection.lost")
    assert engine.state(AGENT) is AvatarState.OFFLINE
    engine.emit(AGENT, "connection.restored")
    assert engine.state(AGENT) is AvatarState.WORKING


# ---------------------------------------------------------------------- #
# completed 瞬态（逻辑时钟 tick 回 idle）
# ---------------------------------------------------------------------- #
def test_completed_expires_via_tick():
    engine, clock = make_engine(completed_ttl_seconds=3.0)
    notifications = []
    engine.subscribe(lambda snap, event: notifications.append((snap, event)))
    engine.emit(AGENT, "task.done", task_id="t1")
    assert engine.state(AGENT) is AvatarState.COMPLETED
    clock.advance(2.0)
    assert engine.tick() == []
    assert engine.state(AGENT) is AvatarState.COMPLETED
    clock.advance(1.1)
    changed = engine.tick()
    assert [snap.state for snap in changed] == [AvatarState.IDLE]
    assert engine.state(AGENT) is AvatarState.IDLE
    # 到期通知 event 为 None。
    assert notifications[-1][0].state is AvatarState.IDLE
    assert notifications[-1][1] is None


def test_completed_expires_on_snapshot_after_clock_advance():
    engine, clock = make_engine(completed_ttl_seconds=1.0)
    engine.emit(AGENT, "task.done", task_id="t1")
    clock.advance(2.0)
    assert engine.snapshot(AGENT).state is AvatarState.IDLE


def test_completed_expiry_does_not_disturb_working_task():
    engine, clock = make_engine(completed_ttl_seconds=1.0)
    engine.emit(AGENT, "task.done", task_id="t1")
    engine.emit(AGENT, "plan.done", task_id="t2")
    clock.advance(2.0)
    engine.tick()
    snapshot = engine.snapshot(AGENT)
    assert snapshot.state is AvatarState.WORKING
    assert snapshot.tasks["t1"] is AvatarState.IDLE
    assert snapshot.tasks["t2"] is AvatarState.WORKING


# ---------------------------------------------------------------------- #
# 快照
# ---------------------------------------------------------------------- #
def test_snapshot_single_all_and_unknown():
    engine, _ = make_engine()
    unknown = engine.snapshot("nobody")
    assert unknown.state is AvatarState.IDLE
    assert unknown.label_zh == "待命"
    assert unknown.locked is False
    assert engine.snapshot_all() == {}  # 查询未知员工不登记

    engine.register_agent("agent-b")
    engine.emit("agent-a", "approval.requested", task_id="t1")
    all_snapshots = engine.snapshot_all()
    assert set(all_snapshots) == {"agent-a", "agent-b"}
    snap = all_snapshots["agent-a"]
    assert snap.state is AvatarState.AWAITING_APPROVAL
    assert snap.label_zh == "等待审批"
    assert snap.locked is True
    data = snap.to_dict()
    assert data["agent_id"] == "agent-a"
    assert data["state"] == "awaiting_approval"
    assert data["label_zh"] == "等待审批"
    assert data["locked"] is True
    assert data["tasks"] == {"t1": "awaiting_approval"}
    assert data["last_seq"] == 1
    assert data["last_event_id"]
    assert data["updated_at_iso"]


# ---------------------------------------------------------------------- #
# 订阅回调
# ---------------------------------------------------------------------- #
def test_subscribe_filter_unsubscribe_and_exception_isolation():
    engine, _ = make_engine()
    received_a, received_all = [], []
    unsubscribe_a = engine.subscribe(
        lambda snap, event: received_a.append(snap.state), agent_id="agent-a"
    )
    engine.subscribe(lambda snap, event: received_all.append(snap.agent_id))

    def broken(snap, event):
        raise RuntimeError("subscriber boom")

    engine.subscribe(broken)
    engine.emit("agent-a", "msg.sent", task_id="t1")
    engine.emit("agent-b", "msg.sent", task_id="t1")
    assert received_a == [AvatarState.THINKING]
    assert received_all == ["agent-a", "agent-b"]
    assert len(engine.callback_errors) == 2
    assert engine.state("agent-a") is AvatarState.THINKING  # 引擎不受影响

    unsubscribe_a()
    engine.emit("agent-a", "plan.started", task_id="t1")
    assert received_a == [AvatarState.THINKING]
    assert received_all == ["agent-a", "agent-b", "agent-a"]


def test_no_notification_when_state_unchanged():
    engine, _ = make_engine()
    seen = []
    engine.subscribe(lambda snap, event: seen.append(snap.state))
    engine.emit(AGENT, "plan.done", task_id="t1")   # working
    engine.emit(AGENT, "plan.done", task_id="t1")   # 仍 working
    assert seen == [AvatarState.WORKING]
