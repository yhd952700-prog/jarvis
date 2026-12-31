"""heartbeat 链收敛回归测试（2026-12-17）。

旧毛病：seed key ``jarvis.local.heartbeat:start:<now>`` 每次重启播一条
新链、旧链自续排不死，链数随重启累积（REPORT-taskiq-eval §3B）。

覆盖：多次 seed/跨 slot 重启模拟只剩一条链、存量多链启动收敛
（保留一条、其余 cancelled 且行不删、Space 行不触碰）、间隔配置
变更/远未来残留重播、并发 seed 原子性、heartbeat 正常执行续链
不回归。
"""

from __future__ import annotations

import asyncio
import sqlite3
import threading
import time
from datetime import datetime, timedelta
from pathlib import Path

import pytest

from src.tasks.local_handlers import (
    HEARTBEAT_KEY_PREFIX,
    LOCAL_HEARTBEAT_JOB,
    heartbeat_job_key,
    heartbeat_slot,
    heartbeat_slot_start,
    register_local_jobs,
    seed_heartbeat,
)
from src.tasks.local_scheduler import (
    ACTIVE_STATUSES,
    CANCELLED,
    PENDING,
    RUNNING,
    JobKeyConflictError,
    LocalScheduler,
    QueueFull,
)

START = datetime(2026, 12, 17, 12, 0, 0)  # naive UTC，300s slot 对齐


class FakeClock:
    def __init__(self, start: datetime = START) -> None:
        self.current = start

    def __call__(self) -> datetime:
        return self.current

    def advance(self, seconds: float) -> None:
        self.current += timedelta(seconds=seconds)


@pytest.fixture(autouse=True)
def _default_interval(monkeypatch):
    monkeypatch.delenv("JARVIS_LOCAL_HEARTBEAT_INTERVAL", raising=False)


def _scheduler(tmp_path: Path, clock: FakeClock, events=None, **kwargs) -> LocalScheduler:
    kwargs.setdefault("tick_seconds", 0.01)
    if events is not None:
        kwargs.setdefault(
            "audit_sink",
            lambda action, outcome, details: events.append((action, outcome, details)),
        )
    else:
        kwargs.setdefault("audit_sink", lambda action, outcome, details: None)
    return LocalScheduler(str(tmp_path / "sched.db"), now_fn=clock, **kwargs)


def _active_heartbeats(sched: LocalScheduler, *, space_id=None) -> list[dict]:
    return [
        job
        for job in sched.list_jobs(None, 500)
        if job["job_name"] == LOCAL_HEARTBEAT_JOB
        and job["status"] in ACTIVE_STATUSES
        and job["space_id"] == space_id
    ]


async def _drive(scheduler, predicate, timeout=5.0) -> bool:
    runner = asyncio.create_task(scheduler.run())
    try:
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            if predicate():
                return True
            await asyncio.sleep(0.01)
        return predicate()
    finally:
        scheduler.stop()
        await asyncio.wait_for(runner, timeout=2.0)


def _legacy_chain(sched, clock, *, offset_seconds, tag):
    """按旧实现形态造一条存量链行（start:<now> seed key）。"""
    run_at = clock() + timedelta(seconds=offset_seconds)
    return sched.enqueue(
        LOCAL_HEARTBEAT_JOB,
        run_at=run_at,
        job_key=f"{HEARTBEAT_KEY_PREFIX}:start:{tag}",
        payload={"interval_seconds": 300.0},
    )


# ------------------------------------------------------------ 幂等播种


def test_seed_many_times_same_slot_one_chain(tmp_path):
    clock = FakeClock()
    sched = _scheduler(tmp_path, clock)
    ids = {seed_heartbeat(sched) for _ in range(5)}
    assert len(ids) == 1
    active = _active_heartbeats(sched)
    assert len(active) == 1
    assert active[0]["job_key"] == heartbeat_job_key(300.0, heartbeat_slot(clock(), 300.0))
    assert active[0]["run_at"] == clock().isoformat()  # 当前 slot 立即跑
    sched.close()


def test_restart_across_slots_without_running_stays_one_chain(tmp_path):
    """重启模拟：进程每次 seed 后没来得及 tick 就死，跨多个 slot。"""
    clock = FakeClock()
    sched = _scheduler(tmp_path, clock)
    first = seed_heartbeat(sched)
    for advance in (301, 1000, 86400):
        clock.advance(advance)
        assert seed_heartbeat(sched) == first  # 保留逾期链，不播新链
        assert len(_active_heartbeats(sched)) == 1
    sched.close()


def test_concurrent_seed_from_separate_instances_one_chain(tmp_path):
    clock = FakeClock()
    instances = [_scheduler(tmp_path, clock) for _ in range(4)]
    errors: list[BaseException] = []

    def _seed(sched):
        try:
            for _ in range(3):
                seed_heartbeat(sched)
        except BaseException as exc:  # noqa: BLE001 - 收集后统一断言
            errors.append(exc)

    threads = [threading.Thread(target=_seed, args=(s,)) for s in instances]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(timeout=10)
    assert not errors
    assert len(_active_heartbeats(instances[0])) == 1
    for sched in instances:
        sched.close()


# ------------------------------------------------------------ 存量收敛


def test_legacy_multiple_chains_converge_keep_one_cancel_rest(tmp_path):
    clock = FakeClock()
    events: list = []
    sched = _scheduler(tmp_path, clock, events)
    overdue = _legacy_chain(sched, clock, offset_seconds=-120, tag="a")
    dup1 = _legacy_chain(sched, clock, offset_seconds=60, tag="b")
    dup2 = sched.enqueue(
        LOCAL_HEARTBEAT_JOB,
        run_at=clock() + timedelta(seconds=120),
        job_key=f"{HEARTBEAT_KEY_PREFIX}:{(clock() + timedelta(seconds=120)).isoformat()}",
        payload={"interval_seconds": 300.0},
    )
    # Space 归属同名行与其它作业：收敛绝不触碰。
    space_row = sched.enqueue(
        LOCAL_HEARTBEAT_JOB,
        run_at=clock(),
        job_key="space-heartbeat",
        payload={"interval_seconds": 300.0},
        space_id="space-a",
    )
    other = sched.enqueue("jarvis.other", run_at=clock(), job_key="other-1")

    kept = seed_heartbeat(sched)

    assert kept == overdue  # 保留最早到期的 pending 链
    active = _active_heartbeats(sched)
    assert [job["id"] for job in active] == [overdue]
    for dup in (dup1, dup2):
        row = sched.get_job(dup)
        assert row is not None  # 标记取消，不删行
        assert row["status"] == CANCELLED
    assert sched.get_job(space_row)["status"] == PENDING
    assert sched.get_job(other)["status"] == PENDING
    converged = [e for e in events if e[0] == "local_scheduler.heartbeat_converged"]
    assert len(converged) == 1
    assert sorted(converged[0][2]["cancelled_job_ids"]) == sorted([dup1, dup2])
    # 再 seed（又一次重启）仍一条，不重复取消、不播新行。
    assert seed_heartbeat(sched) == overdue
    assert len(_active_heartbeats(sched)) == 1
    sched.close()


def test_stale_running_plus_pending_next_keeps_pending(tmp_path):
    """崩溃残留：running 行 + 已排好的下一跳 pending，保留 pending。"""
    clock = FakeClock()
    sched = _scheduler(tmp_path, clock)
    running_id = _legacy_chain(sched, clock, offset_seconds=-60, tag="run")
    next_slot = heartbeat_slot(clock(), 300.0) + 1
    pending_id = sched.enqueue(
        LOCAL_HEARTBEAT_JOB,
        run_at=heartbeat_slot_start(next_slot, 300.0),
        job_key=heartbeat_job_key(300.0, next_slot),
        payload={"interval_seconds": 300.0, "slot": next_slot},
    )
    conn = sqlite3.connect(str(tmp_path / "sched.db"))
    conn.execute("UPDATE local_jobs SET status = ? WHERE id = ?", (RUNNING, running_id))
    conn.commit()
    conn.close()

    assert seed_heartbeat(sched) == pending_id
    assert sched.get_job(running_id)["status"] == CANCELLED
    assert [job["id"] for job in _active_heartbeats(sched)] == [pending_id]
    sched.close()


def test_interval_change_reseeds_and_cancels_old_chain(tmp_path, monkeypatch):
    clock = FakeClock()
    sched = _scheduler(tmp_path, clock)
    old = seed_heartbeat(sched)
    monkeypatch.setenv("JARVIS_LOCAL_HEARTBEAT_INTERVAL", "60")
    clock.advance(10)
    new = seed_heartbeat(sched)
    assert new != old
    assert sched.get_job(old)["status"] == CANCELLED
    active = _active_heartbeats(sched)
    assert len(active) == 1
    assert active[0]["payload"]["interval_seconds"] == 60.0
    assert active[0]["run_at"] == clock().isoformat()  # 立即跑，不等旧链
    sched.close()


def test_far_future_chain_is_reseeded_not_kept(tmp_path):
    clock = FakeClock()
    sched = _scheduler(tmp_path, clock)
    far = _legacy_chain(sched, clock, offset_seconds=3600, tag="far")
    kept = seed_heartbeat(sched)
    assert kept != far
    assert sched.get_job(far)["status"] == CANCELLED
    active = _active_heartbeats(sched)
    assert len(active) == 1
    assert active[0]["run_at"] == clock().isoformat()
    sched.close()


def test_seed_key_clash_rolls_back_without_cancelling(tmp_path):
    """seed key 被其它作业占用：报错且旧链原样保留（事务回滚）。"""
    clock = FakeClock()
    sched = _scheduler(tmp_path, clock)
    slot = heartbeat_slot(clock(), 300.0)
    sched.enqueue(
        "jarvis.other",
        run_at=clock(),
        job_key=heartbeat_job_key(300.0, slot),
    )
    # 无合格链（间隔不符）才会走到播种撞 key；两条旧链都应保留。
    legacy1 = sched.enqueue(
        LOCAL_HEARTBEAT_JOB,
        run_at=clock(),
        job_key=f"{HEARTBEAT_KEY_PREFIX}:start:x",
        payload={"interval_seconds": 999.0},
    )
    legacy2 = sched.enqueue(
        LOCAL_HEARTBEAT_JOB,
        run_at=clock() + timedelta(seconds=30),
        job_key=f"{HEARTBEAT_KEY_PREFIX}:start:y",
        payload={"interval_seconds": 999.0},
    )
    with pytest.raises(JobKeyConflictError):
        seed_heartbeat(sched)
    assert sched.get_job(legacy1)["status"] == PENDING
    assert sched.get_job(legacy2)["status"] == PENDING
    sched.close()


def test_seed_queue_full_raises_and_keeps_existing_jobs(tmp_path):
    clock = FakeClock()
    sched = _scheduler(tmp_path, clock, max_queue=1)
    other = sched.enqueue("jarvis.other", run_at=clock(), job_key="other-1")
    with pytest.raises(QueueFull):
        seed_heartbeat(sched)
    assert sched.get_job(other)["status"] == PENDING
    assert _active_heartbeats(sched) == []
    sched.close()


# ------------------------------------------------------------ 正常执行


async def test_heartbeat_runs_chains_and_restart_keeps_pending(tmp_path):
    clock = FakeClock()
    events: list = []
    sched = _scheduler(tmp_path, clock, events)
    register_local_jobs(sched)
    seed_heartbeat(sched)

    def beats() -> int:
        return sum(1 for e in events if e[0] == "local_scheduler.heartbeat")

    # 等静默态而非只等 beats：audit 事件在 handler 内先于下一跳入队与
    # 本跳终态落盘发出，只等 beats==1 就 stop 会在终态提交前取消
    # _execute，排程器按停机口径把本跳 release 回 pending，与下一跳
    # 并存成两条链（CI 实红 pending==2）。断言不变，等待条件加严到
    # 本跳已终态、只剩下一 slot 链行。
    next_slot = heartbeat_slot(clock(), 300.0) + 1
    assert await _drive(
        sched,
        lambda: beats() == 1
        and [j["job_key"] for j in _active_heartbeats(sched)]
        == [heartbeat_job_key(300.0, next_slot)],
    )
    pending = _active_heartbeats(sched)
    assert len(pending) == 1  # 恰好一条下一 slot 链行
    assert pending[0]["job_key"] == heartbeat_job_key(300.0, next_slot)
    assert pending[0]["run_at"] == heartbeat_slot_start(next_slot, 300.0).isoformat()

    # 链已排好时重启 seed：保留 pending，不多播、不多跳。
    assert seed_heartbeat(sched) == pending[0]["id"]
    assert len(_active_heartbeats(sched)) == 1

    clock.advance(300)
    assert await _drive(
        sched,
        lambda: beats() == 2
        and [j["job_key"] for j in _active_heartbeats(sched)]
        == [heartbeat_job_key(300.0, heartbeat_slot(clock(), 300.0) + 1)],
    )
    assert len(_active_heartbeats(sched)) == 1  # 第二跳又续上恰好一条
    sched.close()


async def test_converged_legacy_chain_runs_and_transitions_to_slot_key(tmp_path):
    clock = FakeClock()
    events: list = []
    sched = _scheduler(tmp_path, clock, events)
    register_local_jobs(sched)
    _legacy_chain(sched, clock, offset_seconds=-30, tag="a")
    _legacy_chain(sched, clock, offset_seconds=90, tag="b")
    _legacy_chain(sched, clock, offset_seconds=180, tag="c")
    seed_heartbeat(sched)
    assert len(_active_heartbeats(sched)) == 1

    def beats() -> int:
        return sum(1 for e in events if e[0] == "local_scheduler.heartbeat")

    # 同上：等 legacy 本跳终态落盘、只剩 slot 下一跳的静默态再 stop，
    # 否则 stop 取消 _execute 会把 legacy 行 release 回 pending 与
    # slot 行并存（CI 实红 assert len(pending)==1 实 2）。断言不变。
    assert await _drive(
        sched,
        lambda: beats() == 1
        and [j["job_key"] for j in _active_heartbeats(sched)]
        == [heartbeat_job_key(300.0, heartbeat_slot(clock(), 300.0) + 1)],
    )
    pending = _active_heartbeats(sched)
    assert len(pending) == 1
    # 保留的 legacy 链跑完后，下一跳已是 slot key，链完成迁移。
    assert pending[0]["job_key"] == heartbeat_job_key(
        300.0, heartbeat_slot(clock(), 300.0) + 1
    )
    sched.close()


async def test_fractional_interval_boundary_chains_into_future(tmp_path):
    """33.3s 这类非整数间隔在 slot 边界反算不落回当前 slot 断链。"""
    from src.tasks.local_handlers import local_heartbeat

    clock = FakeClock(heartbeat_slot_start(1000, 33.3))
    sched = _scheduler(tmp_path, clock)
    result = await local_heartbeat(sched, 33.3)
    pending = _active_heartbeats(sched)
    assert len(pending) == 1
    assert pending[0]["run_at"] > clock().isoformat()
    assert result["next_run_at"] == pending[0]["run_at"]
    sched.close()
