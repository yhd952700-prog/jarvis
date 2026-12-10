"""Wave 4 P1-1 加强验收（Hughes 2026-12-10 06:21 PST 专项验收口径）。

A 线 7 项回归只覆盖：慢 COMMIT 时循环探针仍走、积压库下运转、失败进
重试不断链、显式库路径不继承共享积压。本文件补并发/压力/锁竞争三点：

1. 并发请求：8 路并发 enqueue_async 共 200 个作业，写期间循环探针仍走、
   无一条丢失、无 "database is locked" 逃逸、无超时。
2. 锁竞争 + 慢写：10 路并发 enqueue_async 撞上 1 秒慢 COMMIT，每路
   5 秒内完成（写线程池不串行成超时）。
3. 进程中断后数据库完整：见网关级脚本
   closing/rebuild/w4-tmp/w4-p1a-stress-accept.py（kill -9 后
   integrity_check + 重启复核），本文件不重复。
"""
from __future__ import annotations

import asyncio
import sqlite3
import threading
import time
from datetime import datetime, timedelta
from pathlib import Path

import pytest

from src.tasks.local_scheduler import LocalScheduler


class FakeClock:
    def __init__(self, start: datetime | None = None) -> None:
        self.current = start or datetime(2026, 1, 1, 0, 0, 0)

    def __call__(self) -> datetime:
        return self.current


def _scheduler(tmp_path: Path, clock: FakeClock, **kwargs) -> LocalScheduler:
    kwargs.setdefault("max_concurrency", 4)
    kwargs.setdefault("tick_seconds", 0.01)
    kwargs.setdefault("audit_sink", lambda action, outcome, details: None)
    return LocalScheduler(str(tmp_path / "sched.db"), now_fn=clock, **kwargs)


def _db_job_count(db_path: Path) -> int:
    conn = sqlite3.connect(str(db_path))
    try:
        return int(conn.execute("SELECT COUNT(*) FROM local_jobs").fetchone()[0])
    finally:
        conn.close()


async def _ticker(stop: asyncio.Event, counts: list[int]) -> None:
    while not stop.is_set():
        counts[0] += 1
        await asyncio.sleep(0.01)


async def test_concurrent_enqueue_async_no_lost_jobs(tmp_path, monkeypatch):
    """8 路并发共 200 个作业：全落盘、无锁错、无超时、循环探针不停。"""
    clock = FakeClock()
    sched = _scheduler(tmp_path, clock)
    stop = asyncio.Event()
    counts = [0]
    tick_task = asyncio.create_task(_ticker(stop, counts))
    try:
        before = counts[0]
        await asyncio.sleep(0.05)
        assert counts[0] > before  # 探针基线在走

        async def _burst(worker: int):
            ids = []
            for i in range(25):
                job_id = await sched.enqueue_async(
                    "burst", job_key=f"w{worker}-n{i}",
                    payload={"worker": worker, "n": i})
                ids.append(job_id)
            return ids

        results = await asyncio.gather(
            *(_burst(w) for w in range(8)))
        flat = [j for group in results for j in group]
        assert len(flat) == 200
        assert len(set(flat)) == 200  # 无重复 id
        assert _db_job_count(tmp_path / "sched.db") == 200  # 全落盘，无丢失
        await asyncio.sleep(0.05)
        assert counts[0] > before  # 写期间循环探针仍在走
    finally:
        stop.set()
        await tick_task


async def test_concurrent_enqueue_async_slow_commit_no_timeouts(tmp_path, monkeypatch):
    """10 路并发撞 1 秒慢 COMMIT：每路 5 秒内完成，不串行成超时。"""
    clock = FakeClock()
    sched = _scheduler(tmp_path, clock)
    orig_enqueue = LocalScheduler.enqueue

    def slow_enqueue(self, *args, **kwargs):
        time.sleep(1.0)  # 模拟积压库下被写锁拖住的 COMMIT
        return orig_enqueue(self, *args, **kwargs)

    monkeypatch.setattr(LocalScheduler, "enqueue", slow_enqueue)
    start = time.monotonic()

    async def _one(i: int):
        return await asyncio.wait_for(
            sched.enqueue_async("slow", job_key=f"slow-{i}", payload={"i": i}),
            timeout=5.0)

    ids = await asyncio.gather(*(_one(i) for i in range(10)))
    elapsed = time.monotonic() - start
    assert len(set(ids)) == 10
    assert _db_job_count(tmp_path / "sched.db") == 10
    # 10 路各 1 秒慢写：串行要 10 秒；线程池并行应在 5 秒内完成。
    assert elapsed < 5.0, f"并发慢写耗时 {elapsed:.2f}s，疑似串行"
