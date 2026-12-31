"""APScheduler 定时触发唯一权威差分测试（触发候选分片 B，2026-12-19）。

裁定：纯定时唤醒（LocalScheduler tick 节奏）归 APScheduler
AsyncIOScheduler + IntervalTrigger（内存 jobstore，只登记一个 tick
job，不存任务真相——任务账本仍是 local_jobs SQLite 单一账本）；
cron 表达式校验/匹配/到点仍归 croniter（APScheduler CronTrigger
不进产品，避免第二套 cron 计算与 DST fold 语义分歧）。手写
``while + wait_for(_stop.wait, tick)`` 定时循环已删。
"""

from __future__ import annotations

import asyncio
from pathlib import Path

import pytest

from src.tasks.local_scheduler import LocalScheduler

REPO_ROOT = Path(__file__).resolve().parents[2]


def _scheduler(tmp_path, **kwargs) -> LocalScheduler:
    kwargs.setdefault("tick_seconds", 0.05)
    return LocalScheduler(str(tmp_path / "sched.db"), **kwargs)


def test_invalid_tick_interval_fail_closed(tmp_path):
    for bad in (0, -1.0, float("nan"), float("inf")):
        with pytest.raises(ValueError):
            _scheduler(tmp_path, tick_seconds=bad)


async def test_run_ticks_via_apscheduler_single_job(tmp_path):
    scheduler = _scheduler(tmp_path)
    ran = asyncio.Event()

    async def handler(**payload):
        ran.set()
        return {"ok": True}

    scheduler.register("probe", handler)
    scheduler.enqueue("probe", payload={}, delay_seconds=0)
    task = asyncio.create_task(scheduler.run())
    try:
        await asyncio.wait_for(ran.wait(), timeout=5)
        status = scheduler.timing_status()
        assert status["engine"] == "apscheduler"
        assert status["running"] is True
        assert status["job_count"] == 1
        assert status["interval_seconds"] == pytest.approx(0.05)
        assert status["next_run_time"]  # APScheduler 算出的下次唤醒
        assert scheduler.running is True
    finally:
        scheduler.stop()
        await asyncio.wait_for(task, timeout=5)
    assert scheduler.running is False
    assert scheduler.timing_status()["running"] is False
    scheduler.close()


async def test_tick_error_fail_closed_propagates(tmp_path):
    """tick 抛错（如宿主租约丢失）必须让 run() 抛错停领，
    不能被 APScheduler 的 job 错误吞掉后假装还在跑。"""
    scheduler = _scheduler(tmp_path)

    async def boom():
        raise RuntimeError("host lease lost (probe)")

    scheduler._tick = boom  # type: ignore[method-assign]
    with pytest.raises(RuntimeError, match="host lease lost"):
        await asyncio.wait_for(scheduler.run(), timeout=5)
    assert scheduler.running is False
    scheduler.close()


async def test_ticks_never_overlap_and_coalesce(tmp_path):
    scheduler = _scheduler(tmp_path)
    active = 0
    peak = 0
    ticks = 0
    real_tick = scheduler._tick

    async def slow_tick():
        nonlocal active, peak, ticks
        active += 1
        peak = max(peak, active)
        ticks += 1
        try:
            await asyncio.sleep(0.16)
            await real_tick()
        finally:
            active -= 1

    scheduler._tick = slow_tick  # type: ignore[method-assign]
    task = asyncio.create_task(scheduler.run())
    try:
        await asyncio.sleep(0.55)
    finally:
        scheduler.stop()
        await asyncio.wait_for(task, timeout=5)
    assert peak == 1
    # 间隔 0.05、单 tick 0.16：coalesce 后约 3-4 次，绝不积压爆发
    assert 2 <= ticks <= 5
    scheduler.close()


def test_single_outlet_no_crontrigger_no_hand_loop():
    src = REPO_ROOT / "src"
    importers = []
    for path in src.rglob("*.py"):
        text = path.read_text(encoding="utf-8", errors="ignore")
        if "apscheduler" in text.lower() and (
            "import apscheduler" in text or "from apscheduler" in text
        ):
            importers.append(path.relative_to(REPO_ROOT).as_posix())
        assert "CronTrigger" not in text, f"CronTrigger 第二 cron 权威: {path}"
    assert importers == ["src/tasks/timing_trigger.py"]
    local = (src / "tasks" / "local_scheduler.py").read_text(encoding="utf-8")
    assert "wait_for(\n                        self._stop.wait()" not in local
    assert "while self._running:" not in local
