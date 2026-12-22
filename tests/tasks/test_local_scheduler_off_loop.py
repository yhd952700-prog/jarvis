"""Wave 4 P1(a)：调度器写操作移出事件循环的回归测试。

背景（Wave 3 期末报告 §1/§6）：``LocalScheduler.enqueue`` 的同步 SQLite
``COMMIT`` 跑在 uvicorn 事件循环线程上；迁移来的调度库积压（3480 jobs /
494 pending，自调度作业每 1-2 秒 churn）可楔住整个网关——两份 SIGABRT
转储示主线程卡在 ``local_scheduler.py:531``、其余约 40 线程空闲。

本文件验证三条：
1. ``enqueue_async`` 的写操作不在事件循环线程上执行，写期间循环仍可响应；
2. 积压库下排程器运转时循环仍可响应（认领/执行/完成全在工作线程）；
3. 自调度失败不阻塞循环、不断链（失败进重试，链靠重试续上）；
4. 显式 ``JARVIS_LOCAL_SCHEDULER_DB`` 的验收网关不继承共享积压库。
"""

from __future__ import annotations

import asyncio
import os
import sqlite3
import threading
import time
from datetime import datetime, timedelta
from pathlib import Path

import pytest

from src.tasks import local_scheduler as local_scheduler_module
from src.tasks.local_scheduler import LocalScheduler, default_scheduler_db


class FakeClock:
    """Deterministic naive-UTC clock, same format as ``src._time.utc_now``."""

    def __init__(self, start: datetime | None = None) -> None:
        self.current = start or datetime(2026, 1, 1, 0, 0, 0)

    def __call__(self) -> datetime:
        return self.current

    def advance(self, seconds: float) -> None:
        self.current = self.current + timedelta(seconds=seconds)


def _scheduler(tmp_path: Path, clock: FakeClock, **kwargs) -> LocalScheduler:
    kwargs.setdefault("max_concurrency", 4)
    kwargs.setdefault("tick_seconds", 0.01)
    kwargs.setdefault("audit_sink", lambda action, outcome, details: None)
    return LocalScheduler(str(tmp_path / "sched.db"), now_fn=clock, **kwargs)


async def _ticker(stop: asyncio.Event, counts: list[int]) -> None:
    """循环响应探针：每拿到一次循环就计数；循环被堵时计数停滞。"""
    while not stop.is_set():
        counts[0] += 1
        await asyncio.sleep(0.01)


# ----------------------------------------------------------------- off-loop write


async def test_enqueue_async_writes_off_loop_thread(tmp_path, monkeypatch):
    """模拟一次 1 秒慢 COMMIT：写期间循环探针仍在走，且写不在循环线程上。"""
    clock = FakeClock()
    sched = _scheduler(tmp_path, clock)
    loop_ident = threading.get_ident()
    write_idents: list[int] = []
    orig_enqueue = LocalScheduler.enqueue

    def slow_enqueue(self, *args, **kwargs):
        write_idents.append(threading.get_ident())
        time.sleep(1.0)  # 模拟积压库下被写锁拖住的 COMMIT
        return orig_enqueue(self, *args, **kwargs)

    monkeypatch.setattr(LocalScheduler, "enqueue", slow_enqueue)
    stop = asyncio.Event()
    counts = [0]
    tick_task = asyncio.create_task(_ticker(stop, counts))
    try:
        before = counts[0]
        job_id = await sched.enqueue_async("probe", payload={"tag": "off-loop"})
        during = counts[0] - before
    finally:
        stop.set()
        await tick_task
    assert job_id > 0
    assert sched.get_job(job_id)["status"] == "pending"
    # 写跑在工作线程，不在循环线程上
    assert write_idents and all(ident != loop_ident for ident in write_idents)
    # 1 秒慢写期间循环探针至少走了 10 次；若写在循环线程上，探针会被
    # 堵到接近 0 次。阈值按 1.5 核满载主机放宽（实测约 40 次/秒）。
    assert during >= 10, f"loop stalled during slow write: ticks={during}"
    sched.close()


async def test_sync_enqueue_on_loop_thread_warns_once(tmp_path, caplog):
    """同步 enqueue 在循环线程上调用时记一条节流警告（60 秒内只一条）。"""
    import logging

    # 节流时间戳是进程级状态：先复位，避免同进程先跑的 async 测试
    # 已触发过警告导致本用例取不到记录。
    local_scheduler_module._SYNC_ENQUEUE_WARN_LAST = 0.0
    clock = FakeClock()
    sched = _scheduler(tmp_path, clock)
    with caplog.at_level(logging.WARNING, logger="src.tasks.local_scheduler"):
        sched.enqueue("probe", payload={"tag": "sync-on-loop"})
        sched.enqueue("probe", payload={"tag": "sync-on-loop-2"})
    hits = [
        r for r in caplog.records
        if "enqueue_async" in (r.getMessage() or "")
    ]
    assert len(hits) == 1, f"expected exactly one throttled warning, got {len(hits)}"
    sched.close()


# ----------------------------------------------------------------- backlog churn


def _seed_backlog(db_path: str, *, pending: int, clock: FakeClock) -> None:
    """往库里直插 ``pending`` 条待领作业（模拟迁移来的积压库）。"""
    conn = sqlite3.connect(db_path)
    try:
        run_at = clock().isoformat()
        now = clock().isoformat()
        conn.executemany(
            "INSERT INTO local_jobs"
            " (job_key, job_name, payload, status, run_at, attempts,"
            "  max_attempts, backoff_seconds, backoff_multiplier,"
            "  max_backoff_seconds, concurrency_key, timeout_seconds,"
            "  reentrant, created_at, updated_at)"
            " VALUES (?, 'churn', '{}', 'pending', ?, 0, 3, 2.0, 2.0, 300.0,"
            "  'churn', 300.0, 1, ?, ?)",
            [(f"backlog:{i}", run_at, now, now) for i in range(pending)],
        )
        conn.commit()
    finally:
        conn.close()


async def test_backlog_churn_keeps_loop_responsive(tmp_path):
    """2000 条积压待领作业运转时，循环探针仍在走、作业在被认领完成。"""
    clock = FakeClock()
    sched = _scheduler(tmp_path, clock)
    done: list[int] = []

    async def churn(**_: object) -> str:
        done.append(1)
        return "ok"

    sched.register("churn", churn, reentrant=True)
    _seed_backlog(str(tmp_path / "sched.db"), pending=2000, clock=clock)
    assert sched.stats().get("pending") == 2000

    stop = asyncio.Event()
    counts = [0]
    tick_task = asyncio.create_task(_ticker(stop, counts))
    runner = asyncio.create_task(sched.run())
    try:
        deadline = time.monotonic() + 5.0
        # 等两个条件都到（done 先到 50 时探针可能还没走满 50，竞态）。
        while time.monotonic() < deadline and (len(done) < 50 or counts[0] < 50):
            await asyncio.sleep(0.05)
    finally:
        sched.stop()
        stop.set()
        await asyncio.wait_for(runner, timeout=5.0)
        await tick_task
    # 循环探针在排程器运转期间持续前进（未被认领/执行/完成的库操作堵住）
    assert counts[0] >= 50, f"loop stalled under backlog churn: ticks={counts[0]}"
    assert len(done) >= 50, f"backlog not draining: completed={len(done)}"
    sched.close()


async def test_self_schedule_failure_does_not_block_loop(tmp_path, monkeypatch):
    """自调度入队失败：循环仍响应，作业进重试（链不断），重试后链续上。"""
    clock = FakeClock()
    sched = _scheduler(tmp_path, clock)
    attempts: list[int] = []
    orig_enqueue = LocalScheduler.enqueue
    calls = {"n": 0}

    def flaky_enqueue(self, *args, **kwargs):
        # 第一次自调度入队模拟库故障抛错，之后恢复正常。
        if kwargs.get("job_key", "").startswith("chain:") and calls["n"] == 0:
            calls["n"] += 1
            raise sqlite3.OperationalError("database is locked (simulated)")
        return orig_enqueue(self, *args, **kwargs)

    monkeypatch.setattr(LocalScheduler, "enqueue", flaky_enqueue)

    async def chain(interval_seconds: float | None = None, **_: object) -> dict:
        attempts.append(1)
        next_run = sched.now() + timedelta(seconds=30)
        await sched.enqueue_async(
            "chain",
            run_at=next_run,
            job_key=f"chain:{next_run.isoformat()}",
            payload={},
        )
        return {"ok": True}

    sched.register("chain", chain, reentrant=True)
    first_id = sched.enqueue("chain", payload={})
    stop = asyncio.Event()
    counts = [0]
    tick_task = asyncio.create_task(_ticker(stop, counts))
    runner = asyncio.create_task(sched.run())
    try:
        deadline = time.monotonic() + 5.0
        while time.monotonic() < deadline:
            job = sched.get_job(first_id)
            if job and job["status"] == "retry_wait":
                break
            await asyncio.sleep(0.05)
        first = sched.get_job(first_id)
        assert first is not None and first["status"] == "retry_wait", (
            f"failed self-schedule must land in retry_wait, got {first}"
        )
        # 自调度失败后给循环一个 0.5 秒实测窗口：探针必须前进（堵住则为 0）。
        c0 = counts[0]
        await asyncio.sleep(0.5)
        assert counts[0] - c0 >= 3, (
            f"loop stalled after self-schedule failure: {counts[0] - c0}"
        )
        # 链不断：重试后 handler 再次跑通，自调度作业出现。
        clock.advance(5)  # 退避 2 秒已过
        deadline = time.monotonic() + 5.0
        chained = False
        while time.monotonic() < deadline:
            stats = sched.stats()
            if stats.get("pending", 0) >= 1 and len(attempts) >= 2:
                chained = True
                break
            await asyncio.sleep(0.05)
        assert chained, f"chain did not resume after retry: attempts={len(attempts)}"
    finally:
        sched.stop()
        stop.set()
        await asyncio.wait_for(runner, timeout=5.0)
        await tick_task
    sched.close()


# ------------------------------------------------- clean scheduler db for acceptance


async def test_cancel_mid_complete_never_leaves_job_running(tmp_path, monkeypatch):
    """停机取消正好打在 _complete 的 to_thread await 上时，作业不卡 running。

    旧同步代码里完成写与取消之间没有 await 点，不存在这个窗口；改成
    to_thread 后必须有兜底：取消传播前同步 _release（只动仍为 running
    的行），终态为 completed 或 pending，绝不卡 running。
    """
    clock = FakeClock()
    sched = _scheduler(tmp_path, clock)
    orig_complete = LocalScheduler._complete
    started: list[float] = []

    def slow_complete(self, *args, **kwargs):
        started.append(time.monotonic())
        time.sleep(0.5)  # 把完成写窗口拉宽，取消必定打在 await 上
        return orig_complete(self, *args, **kwargs)

    monkeypatch.setattr(LocalScheduler, "_complete", slow_complete)

    async def quick(**_: object) -> str:
        return "ok"

    sched.register("quick", quick, reentrant=True)
    job_id = sched.enqueue("quick", payload={})
    runner = asyncio.create_task(sched.run())
    try:
        deadline = time.monotonic() + 5.0
        while time.monotonic() < deadline and not started:
            await asyncio.sleep(0.01)
        # 终态写已提交（工作线程里跑着）、_execute 正 await 它：
        # 此时停机取消，终态写必须照常落盘。
        assert started, "slow _complete never started"
        assert sched.get_job(job_id)["status"] == "running"
        sched.stop()
        await asyncio.wait_for(runner, timeout=5.0)
    finally:
        if not runner.done():
            sched.stop()
            await asyncio.wait_for(runner, timeout=5.0)
    status = sched.get_job(job_id)["status"]
    # 终态写已提交、取消不释放、run() 停机排空在途写：必为 completed。
    # 若写成 pending（旧兜底的释放逻辑），作业会在下次启动被重跑。
    assert status == "completed", (
        f"cancelled mid-complete must still land completed, got {status!r}"
    )
    sched.close()


def test_explicit_scheduler_db_skips_backlog_migration(tmp_path, monkeypatch):
    """显式 JARVIS_LOCAL_SCHEDULER_DB 时不从共享 workspace 队列迁移积压。

    验收网关就靠这一条：全新路径 = 空库，绝不继承 3480 条 backlog。
    """
    workspace_root = tmp_path / "workspace"
    legacy_db = workspace_root / "queue" / "local_scheduler.db"
    legacy_db.parent.mkdir(parents=True)
    clock = FakeClock()
    legacy = LocalScheduler(str(legacy_db), now_fn=clock,
                            audit_sink=lambda *a: None)
    for i in range(3):
        legacy.enqueue("old", job_key=f"old:{i}", delay_seconds=60)
    legacy.close()

    fresh = tmp_path / "accept" / "queue" / "local_scheduler.db"
    monkeypatch.setenv("JARVIS_WORKSPACE_ROOT", str(workspace_root))
    monkeypatch.setenv("JARVIS_LOCAL_SCHEDULER_DB", str(fresh))
    monkeypatch.delenv("JARVIS_DATA_DIR", raising=False)
    assert default_scheduler_db() == str(fresh)
    sched = LocalScheduler(audit_sink=lambda *a: None)
    try:
        assert sched.db_path == str(fresh)
        assert sched.stats() == {}, f"fresh db must be empty, got {sched.stats()}"
    finally:
        sched.close()
    # 遗留库原封不动（3 条旧作业仍在，没被搬走也没被清空）。
    check = sqlite3.connect(str(legacy_db))
    try:
        assert check.execute("SELECT COUNT(*) FROM local_jobs").fetchone()[0] == 3
    finally:
        check.close()


async def test_heartbeat_async_runs_off_loop_thread(tmp_path, monkeypatch):
    """heartbeat_async 的租约续写同样不在循环线程上。"""
    clock = FakeClock()
    sched = _scheduler(tmp_path, clock)
    loop_ident = threading.get_ident()
    write_idents: list[int] = []
    orig_heartbeat = LocalScheduler.heartbeat

    def slow_heartbeat(self, *args, **kwargs):
        write_idents.append(threading.get_ident())
        time.sleep(0.5)
        return orig_heartbeat(self, *args, **kwargs)

    monkeypatch.setattr(LocalScheduler, "heartbeat", slow_heartbeat)
    stop = asyncio.Event()
    counts = [0]
    tick_task = asyncio.create_task(_ticker(stop, counts))
    try:
        before = counts[0]
        await sched.heartbeat_async()
        during = counts[0] - before
    finally:
        stop.set()
        await tick_task
    assert write_idents and all(ident != loop_ident for ident in write_idents)
    # 0.5 秒慢写期间探针至少走 3 次（实测约 20 次）；堵在循环上则为 0 次。
    assert during >= 3, f"loop stalled during heartbeat write: {during}"
    sched.close()


# Keep the module import light for collectors that import without pytest-asyncio.
__all__ = [
    "test_enqueue_async_writes_off_loop_thread",
    "test_sync_enqueue_on_loop_thread_warns_once",
    "test_backlog_churn_keeps_loop_responsive",
    "test_self_schedule_failure_does_not_block_loop",
    "test_cancel_mid_complete_never_leaves_job_running",
    "test_explicit_scheduler_db_skips_backlog_migration",
    "test_heartbeat_async_runs_off_loop_thread",
]
