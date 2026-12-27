"""mascot-persist: 13 态事件/状态持久化真测试（真 SQLite 落盘+重开）。

覆盖：锁定态 Waiting/Blocked/AwaitingApproval/Paused/Error 重启
不丢、瞬时执行态过期回 idle、completed 按截止过期、seq 不回退
不重复（含被拒事件消耗的 seq）、event_id 去重跨重启、乱序 stale
跨重启、快照压缩后恢复、过期清理（日志行/终态作用域/seen 窗）、
锁定态永不清理、解锁事件重启后仍可解除、sink 失败隔离。
"""

from __future__ import annotations

import sqlite3

import pytest

from src.avatar_state import AvatarState, AvatarStateEngine, AvatarEvent
from src.avatar_state.persistence import AvatarStateStore, attach_persistence


@pytest.fixture
def db_path(tmp_path):
    return str(tmp_path / "avatar_state.db")


def _open(db_path, clock=None, **kwargs):
    engine = AvatarStateEngine(clock=clock)
    store = attach_persistence(engine, db_path, clock=clock, **kwargs)
    return engine, store


def _reopen(db_path, clock=None, **kwargs):
    """模拟网关重启：全新引擎 + 同一落盘文件。"""
    return _open(db_path, clock=clock, **kwargs)


def test_waiting_and_blocked_survive_restart(db_path):
    engine, store = _open(db_path)
    engine.emit("bot-w", "msg.sent")
    engine.emit(
        "bot-w", "user_input.required", task_id="chat:s:turn:1",
        session_id="sess-1", run_id="run-1",
        payload={"prompt": "几点开会？"})
    engine.emit(
        "bot-b", "dependency.blocked", task_id="plan:p1:step:1",
        payload={"reason": "缺客户名单", "waiting_on": "Hughes"})
    store.close()

    engine2, store2 = _reopen(db_path)
    snap_w = engine2.snapshot("bot-w")
    assert snap_w.state is AvatarState.WAITING_FOR_INPUT
    assert snap_w.locked
    assert snap_w.waiting_tasks[0]["prompt"] == "几点开会？"
    assert snap_w.waiting_tasks[0]["session_id"] == "sess-1"
    assert snap_w.waiting_tasks[0]["run_id"] == "run-1"
    snap_b = engine2.snapshot("bot-b")
    assert snap_b.state is AvatarState.BLOCKED
    assert snap_b.blocked_tasks[0]["reason"] == "缺客户名单"
    assert snap_b.blocked_tasks[0]["waiting_on"] == "Hughes"
    assert store2.status()["restore"]["locked_kept"] == 2
    store2.close()


def test_all_locked_states_survive_restart(db_path):
    engine, store = _open(db_path)
    engine.emit("bot-a", "approval.requested", task_id="t1")
    engine.emit("bot-p", "agent.paused")
    engine.emit("bot-e", "task.failed", task_id="t2")
    store.close()

    engine2, store2 = _reopen(db_path)
    assert engine2.snapshot("bot-a").state is (
        AvatarState.AWAITING_APPROVAL)
    assert engine2.snapshot("bot-p").state is AvatarState.PAUSED
    assert engine2.snapshot("bot-e").state is AvatarState.ERROR
    # 锁定语义重启后仍在：普通事件被拦截，解除事件可退出。
    blocked = engine2.emit("bot-a", "msg.sent", task_id="t1")
    assert not blocked.applied
    assert blocked.reason.value == "blocked_locked"
    granted = engine2.emit("bot-a", "approval.granted", task_id="t1")
    assert granted.applied
    store2.close()


def test_transient_executing_states_expire_on_restart(db_path):
    engine, store = _open(db_path)
    engine.emit("bot-t", "tool.start", task_id="t9")
    engine.emit("bot-k", "msg.sent")  # thinking
    engine.emit("bot-l", "session.open")  # listening
    store.close()

    engine2, store2 = _reopen(db_path)
    for bot in ("bot-t", "bot-k", "bot-l"):
        assert engine2.snapshot(bot).state is AvatarState.IDLE, bot
    # 陈旧 running 任务层丢弃，不永久抑制 blocked 聚合。
    assert engine2.snapshot("bot-t").task_states == {}
    assert store2.status()["restore"]["executing_expired"] == 3
    store2.close()


def test_completed_expires_by_absolute_deadline(db_path):
    now = [1000.0]
    engine, store = _open(db_path, clock=lambda: now[0])
    engine.emit("bot-c", "task.done", task_id="t1")
    assert engine.snapshot("bot-c").state is AvatarState.COMPLETED
    store.close()

    now[0] = 1002.0  # 截止 1003 前重启：仍 completed
    engine2, store2 = _reopen(db_path, clock=lambda: now[0])
    assert engine2.snapshot("bot-c").state is AvatarState.COMPLETED
    store2.close()

    now[0] = 1010.0  # 截止后重启：过期回 idle
    engine3, store3 = _reopen(db_path, clock=lambda: now[0])
    assert engine3.snapshot("bot-c").state is AvatarState.IDLE
    store3.close()


def test_seq_never_regresses_or_repeats(db_path):
    engine, store = _open(db_path)
    seqs = [engine.emit("bot", "msg.sent").event.seq,
            engine.emit("bot", "plan.started").event.seq]
    # 被拒事件（未知类型）消耗的 seq 也不回收。
    rejected = engine.emit("bot", "no.such.type")
    assert not rejected.applied
    seqs.append(rejected.event.seq)
    store.close()

    engine2, store2 = _reopen(db_path)
    nxt = engine2.emit("bot", "msg.sent").event.seq
    assert nxt > max(seqs)
    assert nxt not in seqs
    store2.close()

    # 再重启一次仍单调。
    engine3, store3 = _reopen(db_path)
    assert engine3.emit("bot", "msg.sent").event.seq > nxt
    store3.close()


def test_duplicate_event_id_rejected_after_restart(db_path):
    engine, store = _open(db_path)
    first = engine.emit("bot", "msg.sent")
    store.close()

    engine2, store2 = _reopen(db_path)
    again = engine2.apply(AvatarEvent(
        agent_id="bot", type="msg.sent",
        event_id=first.event.event_id))
    assert not again.applied
    assert again.reason.value == "duplicate"
    store2.close()


def test_stale_seq_rejected_after_restart(db_path):
    engine, store = _open(db_path)
    engine.apply(AvatarEvent(agent_id="bot", type="msg.sent", seq=10))
    store.close()

    engine2, store2 = _reopen(db_path)
    stale = engine2.apply(AvatarEvent(agent_id="bot", type="plan.started",
                                seq=5))
    assert not stale.applied
    assert stale.reason.value == "stale"
    # 全局 seq 高水位跨重启：新事件 seq > 10。
    assert engine2.emit("bot", "msg.sent").event.seq > 10
    store2.close()


def test_unlock_after_restart_via_reply_path(db_path):
    engine, store = _open(db_path)
    engine.emit(
        "bot-w", "user_input.required", task_id="chat:s:turn:1",
        session_id="sess-1", payload={"prompt": "几点？"})
    store.close()

    engine2, store2 = _reopen(db_path)
    result = engine2.emit(
        "bot-w", "user_input.received", task_id="chat:s:turn:1",
        session_id="sess-1", payload={"task_completed": True})
    assert result.applied
    assert engine2.snapshot("bot-w").waiting_tasks == ()
    store2.close()


def test_compaction_snapshot_then_restore(db_path):
    engine, store = _open(db_path)
    engine.emit("bot-w", "user_input.required", task_id="chat:s:turn:1",
                payload={"prompt": "几点？"})
    for _ in range(5):
        engine.emit("bot-x", "msg.sent")
    info = store.compact(engine)
    assert info["snapshot_seq"] == 6
    # 压缩后再发事件，重启 = 快照 + 增量日志重放。
    engine.emit("bot-b", "dependency.blocked", task_id="plan:p:step:1",
                payload={"reason": "缺表", "waiting_on": "Hughes"})
    store.close()

    engine2, store2 = _reopen(db_path)
    assert engine2.snapshot("bot-w").state is (
        AvatarState.WAITING_FOR_INPUT)
    assert engine2.snapshot("bot-b").state is AvatarState.BLOCKED
    restore = store2.status()["restore"]
    assert restore["snapshot_seq"] == 6
    assert restore["journal_rows_replayed"] == 1
    assert engine2.emit("bot-x", "msg.sent").event.seq > 7
    store2.close()


def test_expiry_cleanup_prunes_journal_and_terminal_scopes(db_path):
    now = [1_000_000.0]
    engine, store = _open(db_path, clock=lambda: now[0],
                          retention_seconds=3600.0)
    engine.emit("bot-done", "task.done", task_id="old-task")
    engine.emit("bot-w", "user_input.required", task_id="chat:s:turn:1",
                payload={"prompt": "几点？"})
    now[0] += 7200.0  # 超保留期
    engine.emit("bot-x", "msg.sent")
    info = store.compact(engine)
    assert info["deleted_rows"] >= 2
    store.close()

    engine2, store2 = _reopen(db_path, clock=lambda: now[0],
                              retention_seconds=3600.0)
    # 终态旧任务作用域已清理；锁定 waiting 永不清理。
    assert "old-task" not in engine2.snapshot("bot-done").task_states
    assert engine2.snapshot("bot-w").state is (
        AvatarState.WAITING_FOR_INPUT)
    store2.close()


def test_journal_hard_cap_cleanup(db_path):
    engine, store = _open(db_path, max_journal_rows=10,
                          dedup_window=5)
    for _ in range(30):
        engine.emit("bot", "msg.sent")
    store.compact(engine)
    rows = sqlite3.connect(db_path).execute(
        "SELECT COUNT(*) FROM events").fetchone()[0]
    assert rows <= 10
    store.close()
    engine2, store2 = _reopen(db_path, max_journal_rows=10,
                              dedup_window=5)
    assert engine2.emit("bot", "msg.sent").event.seq > 30
    store2.close()


def test_sink_failure_isolated_and_counted(db_path):
    engine = AvatarStateEngine()
    store = AvatarStateStore(db_path)
    store.attach(engine)
    store.close()  # 落盘通道坏掉：状态面不拖垮，错误计数暴露
    result = engine.emit("bot", "msg.sent")
    assert result.applied
    assert engine.snapshot("bot").state is AvatarState.THINKING
    assert len(engine.sink_errors) == 1
    assert store._record_errors == 1  # noqa: SLF001


def test_blocked_aggregation_not_suppressed_by_stale_running(db_path):
    engine, store = _open(db_path)
    engine.emit("bot", "tool.start", task_id="running-task")
    engine.emit("bot", "dependency.blocked", task_id="blocked-task",
                payload={"reason": "缺表", "waiting_on": "Hughes"})
    store.close()

    engine2, store2 = _reopen(db_path)
    # running 任务随旧进程过期，blocked 必须显形不被抑制。
    assert engine2.snapshot("bot").state is AvatarState.BLOCKED
    store2.close()
