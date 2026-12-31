"""E 线分片2 十三态事件 16 项验收（2026-12-17，隔离分支）。

1 13态枚举/标签/优先级 2 每态事件映射覆盖 3 锁定5态拦截
4 锁定退出通道 5 waiting 原因 6 blocked 原因 7 waiting/blocked 聚合抑制
8 agent_id/avatar_id 绑定 9 持久重启 10 Jarvis00 聚合优先级
11 SSE/订阅资源释放 12 attach 失败可重试 13 reset 释放持久连接
14 completed TTL/offline 不复活锁定 15 14x13 表现矩阵
16 去重/stale/unknown + 资源有界（去重窗/异常留痕）
真网关证据见既有 test_mascot_live/jarvis00/persist（本文件轻量回归）。
"""

import pytest

from src.avatar_state import (
    EVENT_STATE_MAP,
    LOCKED_STATES,
    PRIORITY_ORDER,
    STATE_LABELS_ZH,
    UNLOCK_EVENTS,
    AvatarState,
    AvatarStateEngine,
    full_presentation_matrix,
)
from src.avatar_state.engine import MAX_RETAINED_ERRORS, MAX_SEEN_EVENT_IDS


def test_01_thirteen_states_labels_priority():
    assert len(AvatarState) == 13
    assert set(STATE_LABELS_ZH) == set(AvatarState)
    assert set(PRIORITY_ORDER) == set(AvatarState)
    assert len(PRIORITY_ORDER) == 13


def test_02_every_state_has_event_producer_mapping():
    assert set(EVENT_STATE_MAP.values()) == set(AvatarState)


def test_03_locked_states_block_non_unlock():
    assert LOCKED_STATES == {
        AvatarState.AWAITING_APPROVAL, AvatarState.ERROR,
        AvatarState.PAUSED, AvatarState.WAITING_FOR_INPUT,
        AvatarState.BLOCKED,
    }
    eng = AvatarStateEngine()
    eng.emit("a", "approval.requested", task_id="t1")
    r = eng.emit("a", "plan.done", task_id="t1")
    assert not r.applied and r.reason.value == "blocked_locked"
    assert eng.snapshot("a").state is AvatarState.AWAITING_APPROVAL


def test_04_unlock_channels_only():
    assert UNLOCK_EVENTS[AvatarState.WAITING_FOR_INPUT] == {
        "user_input.received"}
    assert UNLOCK_EVENTS[AvatarState.BLOCKED] == {"dependency.resolved"}
    eng = AvatarStateEngine()
    eng.emit("a", "user_input.required", task_id="t1",
             payload={"prompt": "请补时间"})
    for wrong in ("user.cancel", "dependency.resolved"):
        assert not eng.emit("a", wrong, task_id="t1").applied
    assert eng.emit("a", "user_input.received", task_id="t1").applied
    eng.emit("b", "dependency.blocked", task_id="t2",
             payload={"reason": "缺材料", "waiting_on": "Hughes"})
    assert not eng.emit("b", "user_input.received", task_id="t2").applied
    assert eng.emit("b", "dependency.resolved", task_id="t2").applied


def test_05_waiting_reason_detail():
    eng = AvatarStateEngine()
    eng.emit("a", "user_input.required", task_id="t1", run_id="r1",
             session_id="s1", payload={"prompt": "几点出发？"})
    snap = eng.snapshot("a")
    assert snap.state is AvatarState.WAITING_FOR_INPUT and snap.locked
    assert snap.detail["prompt"] == "几点出发？"
    item = snap.waiting_tasks[0]
    assert item["employee_id"] == "a" and item["task_id"] == "t1"
    assert item["run_id"] == "r1" and item["session_id"] == "s1"
    assert item["seq"] >= 1


def test_06_blocked_reason_detail():
    eng = AvatarStateEngine()
    eng.emit("a", "dependency.blocked", task_id="t1", run_id="r1",
             payload={"reason": "缺报价单", "waiting_on": "Hughes"})
    snap = eng.snapshot("a")
    assert snap.state is AvatarState.BLOCKED and snap.locked
    assert snap.detail["reason"] == "缺报价单"
    assert snap.detail["waiting_on"] == "Hughes"
    assert snap.blocked_tasks[0]["reason"] == "缺报价单"


def test_07_aggregation_suppression():
    eng = AvatarStateEngine()
    eng.emit("a", "plan.done", task_id="exec")
    eng.emit("a", "user_input.required", task_id="wait",
             payload={"prompt": "?"})
    snap = eng.snapshot("a")
    assert snap.state is not AvatarState.WAITING_FOR_INPUT
    assert len(snap.waiting_tasks) == 1  # 抑制不藏原因
    eng2 = AvatarStateEngine()
    eng2.emit("a", "plan.done", task_id="exec")
    eng2.emit("a", "dependency.blocked", task_id="blk",
              payload={"reason": "x", "waiting_on": "y"})
    snap2 = eng2.snapshot("a")
    assert snap2.state is not AvatarState.BLOCKED
    assert len(snap2.blocked_tasks) == 1


def test_08_agent_and_avatar_id_binding():
    from src.avatar_state_adapters import (
        emit_runtime_event, get_adapter_stats, reset_adapter_stats,
        reset_avatar_engine, resolve_known_bot_id, validate_avatar_id,
    )
    reset_avatar_engine()
    reset_adapter_stats()
    assert emit_runtime_event("", "msg.sent") is False
    assert get_adapter_stats()["dropped_unattributed"] >= 1
    assert resolve_known_bot_id("jarvis") == "jarvis"
    assert resolve_known_bot_id("") == ""
    assert resolve_known_bot_id(None) == ""
    assert validate_avatar_id("jarvis-family-01") == "jarvis-family-01"
    assert validate_avatar_id("custom") == "custom"
    assert validate_avatar_id("") == ""
    with pytest.raises(ValueError):
        validate_avatar_id("jarvis-family-00")
    with pytest.raises(ValueError):
        validate_avatar_id("jarvis-family-99")
    eng = AvatarStateEngine()
    with pytest.raises(ValueError):
        eng.emit("a", "msg.sent", employee_id="b")


def test_09_persistence_restart_locked_survives(tmp_path):
    from src.avatar_state.persistence import attach_persistence
    db = str(tmp_path / "avatar.db")
    eng = AvatarStateEngine()
    store = attach_persistence(eng, db)
    eng.emit("a", "user_input.required", task_id="t1",
             payload={"prompt": "请确认"})
    eng.emit("b", "plan.done", task_id="t2")
    seq_before = eng.snapshot("a").last_seq
    store.close()
    eng2 = AvatarStateEngine()
    store2 = attach_persistence(eng2, db)
    try:
        snap = eng2.snapshot("a")
        assert snap.state is AvatarState.WAITING_FOR_INPUT
        assert snap.detail["prompt"] == "请确认"
        assert snap.last_seq == seq_before
        # 瞬时执行态重启过期回 idle，不冒充工作中。
        assert eng2.snapshot("b").state is AvatarState.IDLE
        r = eng2.emit("a", "user_input.received", task_id="t1")
        assert r.applied and r.event.seq > seq_before
    finally:
        store2.close()


def test_10_jarvis00_aggregation_rank():
    from src.api.avatar_state_api import _JARVIS_STATE_RANK
    assert set(_JARVIS_STATE_RANK) == set(AvatarState)
    assert (_JARVIS_STATE_RANK[AvatarState.ERROR]
            > _JARVIS_STATE_RANK[AvatarState.AWAITING_APPROVAL]
            > _JARVIS_STATE_RANK[AvatarState.WAITING_FOR_INPUT]
            > _JARVIS_STATE_RANK[AvatarState.BLOCKED]
            > _JARVIS_STATE_RANK[AvatarState.WORKING]
            > _JARVIS_STATE_RANK[AvatarState.IDLE]
            > _JARVIS_STATE_RANK[AvatarState.OFFLINE])


def test_11_subscribe_unsubscribe_releases():
    eng = AvatarStateEngine()
    seen = []
    unsub = eng.subscribe(lambda snap, ev: seen.append(snap.agent_id))
    eng.emit("a", "msg.sent")
    unsub()
    unsub()  # 幂等
    eng.emit("a", "plan.done")
    assert seen == ["a"]
    assert eng._subscribers == {}


def test_12_attach_failure_rolls_back_for_retry(monkeypatch):
    import src.avatar_state_adapters as adapters

    class BoomBus:
        def subscribe(self, *args, **kwargs):
            raise RuntimeError("bus down")

    monkeypatch.setitem(adapters._attached, "kernel", False)
    with pytest.raises(RuntimeError):
        adapters.attach_kernel_event_bus(bus=BoomBus())
    assert adapters._attached["kernel"] is False  # 可重试，不假装已接


def test_13_reset_closes_persist_store():
    import src.avatar_state_adapters as adapters
    closed = []

    class FakeStore:
        def close(self):
            closed.append(True)

    adapters._persist_store = FakeStore()
    adapters._persist_error = "stale"
    adapters.reset_avatar_engine()
    assert closed == [True]
    assert adapters._persist_store is None
    assert adapters._persist_error is None


def test_14_completed_ttl_and_offline_no_revive():
    now = [1000.0]
    eng = AvatarStateEngine(clock=lambda: now[0],
                            completed_ttl_seconds=3.0)
    eng.emit("a", "task.done", task_id="t1")
    assert eng.snapshot("a").state is AvatarState.COMPLETED
    now[0] += 10.0
    assert eng.snapshot("a").state is AvatarState.IDLE
    eng.emit("b", "approval.requested", task_id="t2")
    r = eng.emit("b", "connection.restored", task_id="t2")
    assert not r.applied  # 锁定不由 restored 复活/解除
    assert eng.snapshot("b").state is AvatarState.AWAITING_APPROVAL


def test_15_presentation_matrix_14x13():
    matrix = full_presentation_matrix()
    assert len(matrix) == 14
    assert all(len(states) == 13 for states in matrix.values())


def test_16_dedup_stale_unknown_and_bounded_resources():
    eng = AvatarStateEngine()
    import uuid
    evt_id = str(uuid.uuid4())
    r1 = eng.emit("a", "msg.sent", event_id=evt_id)
    assert r1.applied
    r2 = eng.emit("a", "msg.sent", event_id=evt_id)
    assert not r2.applied and r2.reason.value == "duplicate"
    r3 = eng.emit("a", "no.such.event")
    assert not r3.applied and r3.reason.value == "unknown_type"
    for i in range(MAX_SEEN_EVENT_IDS + 50):
        eng.remember_event_id(f"bulk-{i}")
    assert len(eng._seen_event_ids) == MAX_SEEN_EVENT_IDS
    assert "bulk-0" not in eng._seen_event_ids
    bad = AvatarStateEngine(
        event_sink=lambda e, r: (_ for _ in ()).throw(RuntimeError("x")))
    for _ in range(MAX_RETAINED_ERRORS + 20):
        bad.emit("a", "msg.sent")
    assert len(bad.sink_errors) == MAX_RETAINED_ERRORS
