"""B-10 调度宿主：DB 宿主租约 fail-closed + 启动清单一致性。

租约：同库第二宿主 run() 必须被拒且不回收/不领任务；租约过期
可接管；运行中租约被清/接管则停领新任务；退出释放租约。
清单：核心作业注册集与清单一致、播种顺序锁定、网关三线程
名字只在 startup_manifest 定义。
"""
from __future__ import annotations

import asyncio
import sqlite3
from datetime import datetime, timedelta
from pathlib import Path

import pytest

from src.tasks.local_scheduler import (
    LocalScheduler,
    SchedulerHostLeaseBusy,
    SchedulerHostLeaseLost,
)

SRC = Path(__file__).resolve().parents[2] / "src"


def _scheduler(tmp_path, name="sched.db", **kw):
    kw.setdefault("tick_seconds", 0.01)
    return LocalScheduler(str(tmp_path / name), **kw)


async def _run_briefly(scheduler, seconds=0.15):
    task = asyncio.create_task(scheduler.run())
    # Poll until the host lease is actually held: a fixed sleep
    # races the db-write thread under CI load (second host read
    # not-running simply because acquire had not landed yet).
    deadline = asyncio.get_event_loop().time() + 10.0
    while not scheduler.running and not task.done():
        if asyncio.get_event_loop().time() > deadline:
            break
        await asyncio.sleep(0.01)
    await asyncio.sleep(seconds)
    return task


def test_second_host_rejected_and_does_not_claim(tmp_path):
    async def scenario():
        first = _scheduler(tmp_path, owner="host-a")
        ran = []

        async def handler():
            ran.append(1)
            return "ok"

        first.register("job.x", handler, reentrant=True)
        first.enqueue("job.x", delay_seconds=3600, job_key="k1")
        task = await _run_briefly(first)
        assert first.running
        status = first.host_lease_status()
        assert status and status["owner"] == "host-a"
        assert status["held_by_self"]

        second = _scheduler(tmp_path, owner="host-b")
        second.register("job.x", handler, reentrant=True)
        with pytest.raises(SchedulerHostLeaseBusy):
            await second.run()
        assert not second.running
        # 第二宿主没有回收/领走任务：仍 pending，handler 未跑。
        job = second.get_job(1)
        assert job["status"] == "pending"
        assert ran == []

        first.stop()
        await asyncio.wait_for(task, timeout=5)
        # 退出释放租约：第二宿主现在可接管。
        assert first.host_lease_status() is None
        task2 = await _run_briefly(second)
        assert second.running
        second.stop()
        await asyncio.wait_for(task2, timeout=5)
        first.close()
        second.close()

    asyncio.run(scenario())


def test_expired_lease_can_be_taken_over(tmp_path):
    async def scenario():
        clock = {"now": datetime(2026, 12, 19, 12, 0, 0)}
        first = _scheduler(tmp_path, owner="host-a",
                           host_lease_seconds=30,
                           now_fn=lambda: clock["now"])
        task = await _run_briefly(first)
        assert first.running
        # 模拟宿主被杀：不 stop、不释放，时钟越过租约期。
        clock["now"] += timedelta(seconds=31)
        second = _scheduler(tmp_path, owner="host-b",
                            host_lease_seconds=30,
                            now_fn=lambda: clock["now"])
        task2 = await _run_briefly(second)
        assert second.running
        # 第一宿主下个 tick 续期发现租约已失 → 停领并退出。
        with pytest.raises(SchedulerHostLeaseLost):
            await asyncio.wait_for(task, timeout=5)
        assert not first.running
        second.stop()
        await asyncio.wait_for(task2, timeout=5)
        first.close()
        second.close()

    asyncio.run(scenario())


def test_lease_row_deleted_mid_run_stops_claiming(tmp_path):
    async def scenario():
        scheduler = _scheduler(tmp_path, owner="host-a",
                               host_lease_seconds=0.05)
        task = await _run_briefly(scheduler)
        assert scheduler.running
        conn = sqlite3.connect(str(tmp_path / "sched.db"))
        conn.execute("DELETE FROM local_scheduler_host_lease")
        conn.commit()
        conn.close()
        with pytest.raises(SchedulerHostLeaseLost):
            await asyncio.wait_for(task, timeout=5)
        assert not scheduler.running
        scheduler.close()

    asyncio.run(scenario())


def test_acquire_db_error_fail_closed(tmp_path):
    scheduler = _scheduler(tmp_path, owner="host-a")
    conn = sqlite3.connect(str(tmp_path / "sched.db"))
    conn.execute("DROP TABLE local_scheduler_host_lease")
    conn.commit()
    conn.close()
    with pytest.raises(RuntimeError, match="fail-closed"):
        asyncio.run(scheduler.run())
    assert not scheduler.running
    scheduler.close()


def test_host_lease_busy_reason_precheck(tmp_path):
    from src.tasks.scheduler_host import host_lease_busy_reason

    async def scenario():
        first = _scheduler(tmp_path, owner="host-a")
        task = await _run_briefly(first)
        second = _scheduler(tmp_path, owner="host-b")
        reason = host_lease_busy_reason(second)
        assert reason and "host-a" in reason
        assert host_lease_busy_reason(first) is None
        first.stop()
        await asyncio.wait_for(task, timeout=5)
        assert host_lease_busy_reason(second) is None
        first.close()
        second.close()

    asyncio.run(scenario())


def test_job_manifest_matches_registration(tmp_path, monkeypatch):
    monkeypatch.setenv("JARVIS_LOCAL_SCHEDULER_DB",
                       str(tmp_path / "manifest.db"))
    from src.tasks.local_handlers import (
        build_local_scheduler,
        local_job_manifest,
        optional_job_group_manifest,
    )

    scheduler = build_local_scheduler()
    try:
        registered = set(scheduler.registered_jobs())
        core = {spec.name for spec in local_job_manifest()}
        assert core <= registered
        # 播种顺序锁定（历史 seed_local_jobs 顺序）。
        seeded = [s.name for s in sorted(
            (s for s in local_job_manifest() if s.seed),
            key=lambda s: s.seed_order)]
        assert seeded == [
            "jarvis.local.heartbeat", "jarvis.backup.daily",
            "jarvis.retention.daily", "jarvis.email.poll",
            "jarvis.routines.triggers", "jarvis.bot.patrol",
            "jarvis.routine.fire", "jarvis.memory.sleep.daily",
            "jarvis.cost_anomaly.daily", "jarvis.task_residual.poll",
            "jarvis.dispatch.watchdog",
        ]
        groups = optional_job_group_manifest()
        assert [g.key for g in groups] == [
            "system_jobs", "update_check", "intel_weekly",
            "morning_brief", "content_patrol", "daily_summary"]
        assert {g.seed_phase for g in groups} == {
            "combined", "seed_local_tail", "after_seed"}
    finally:
        scheduler.close()


def test_gateway_thread_names_only_in_manifest():
    from src.common.startup_manifest import GATEWAY_STARTUP_THREADS

    names = [t.thread_name for t in GATEWAY_STARTUP_THREADS]
    assert names == ["metrics-evaluator", "local-scheduler-host",
                     "chat-stack-warmup"]
    main_src = (SRC / "gateway" / "main.py").read_text(encoding="utf-8")
    for name in names:
        assert f'name="{name}"' not in main_src, (
            f"线程名 {name} 只能在 startup_manifest 定义")
    assert main_src.count("startup_thread(") == 3
