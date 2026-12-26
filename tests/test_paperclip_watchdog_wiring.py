"""Paperclip B：dispatch watchdog 定时接线负测。

过期回收+wake重排、未过期不回收、重复扫描幂等、跨Space全扫、
扫描失败上抛但链已续排、manifest注册守卫。
"""

import sqlite3
import time

import pytest

from src.integrations.paperclip.task_dispatch import TaskDispatchStore
from src.tasks import local_handlers
from src.tasks.local_scheduler import LocalScheduler


def _claimed(store, task, space, lease, now=None):
    wake = store.request_wake(
        task_id=task, space_id=space, agent_id="a1", source="test",
        idempotency_key=f"k-{task}")
    claimed = store.claim_dispatch(
        task_id=task, space_id=space, agent_id="a1",
        wake_id=wake["wake_id"], lease_seconds=lease, now=now)
    assert claimed["claimed"]
    return wake


def _scheduler(tmp_path, monkeypatch, store):
    monkeypatch.setattr(
        "src.integrations.paperclip.task_dispatch.get_dispatch_store",
        lambda: store)
    scheduler = LocalScheduler(str(tmp_path / "sched.db"))
    local_handlers.register_local_jobs(scheduler)
    return scheduler


def test_manifest_registers_watchdog_once():
    specs = [s for s in local_handlers.local_job_manifest()
             if s.name == local_handlers.DISPATCH_WATCHDOG_JOB]
    assert len(specs) == 1
    assert specs[0].seed == "seed_dispatch_watchdog"
    assert callable(getattr(local_handlers, specs[0].handler_factory))
    assert callable(getattr(local_handlers, specs[0].seed))


@pytest.mark.asyncio
async def test_poll_reclaims_expired_requeues_and_is_idempotent(
        tmp_path, monkeypatch):
    store = TaskDispatchStore(str(tmp_path / "dispatch.db"))
    # lease 下限 1s：用过去时刻认领造确定性过期，不靠 sleep 竞速
    # （CI 快机 sleep 0.1 未过期、本地慢机靠调度耗时凑过期）。
    _claimed(store, "stale", "s1", lease=1, now=time.time() - 10)
    _claimed(store, "fresh", "s2", lease=3600)
    scheduler = _scheduler(tmp_path, monkeypatch, store)
    try:
        assert (local_handlers.DISPATCH_WATCHDOG_JOB
                in scheduler.registered_jobs())
        result = await local_handlers.dispatch_watchdog_poll(
            scheduler, interval_seconds=300)
        assert result["expired_count"] == 1
        assert result["expired"][0]["task_id"] == "stale"
        assert result["expired"][0]["space_id"] == "s1"
        assert result["expired"][0]["wake_requeued"] is True
        # 未过期（另一Space）不回收；重复扫描幂等。
        again = await local_handlers.dispatch_watchdog_poll(
            scheduler, interval_seconds=300)
        assert again["expired_count"] == 0
        status = store.status(task_id="fresh", space_id="s2")
        assert status["live_claim"] is not None
        # 链已续排（slot去重，同slot只一条pending）。
        conn = sqlite3.connect(str(tmp_path / "sched.db"))
        rows = conn.execute(
            "SELECT status FROM local_jobs WHERE job_name=?",
            (local_handlers.DISPATCH_WATCHDOG_JOB,)).fetchall()
        conn.close()
        assert rows and all(r[0] == "pending" for r in rows)
    finally:
        scheduler.close()


@pytest.mark.asyncio
async def test_poll_failure_raises_but_chain_enqueued(
        tmp_path, monkeypatch):
    class Boom:
        def watchdog_scan(self):
            raise RuntimeError("boom")

    scheduler = _scheduler(tmp_path, monkeypatch, Boom())
    try:
        with pytest.raises(RuntimeError):
            await local_handlers.dispatch_watchdog_poll(
                scheduler, interval_seconds=300)
        conn = sqlite3.connect(str(tmp_path / "sched.db"))
        rows = conn.execute(
            "SELECT status FROM local_jobs WHERE job_name=?",
            (local_handlers.DISPATCH_WATCHDOG_JOB,)).fetchall()
        conn.close()
        assert len(rows) == 1 and rows[0][0] == "pending"
    finally:
        scheduler.close()


@pytest.mark.asyncio
async def test_poll_rejects_too_small_interval(tmp_path, monkeypatch):
    store = TaskDispatchStore(str(tmp_path / "dispatch.db"))
    scheduler = _scheduler(tmp_path, monkeypatch, store)
    try:
        with pytest.raises(ValueError):
            await local_handlers.dispatch_watchdog_poll(
                scheduler, interval_seconds=1)
    finally:
        scheduler.close()
