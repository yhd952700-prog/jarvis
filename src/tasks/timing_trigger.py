"""纯定时唤醒唯一权威：APScheduler（触发候选分片 B，2026-12-19）。

裁定与边界
----------
* Hughes 令等触发的成熟代码也装入。纯定时触发（LocalScheduler 的
  tick 节奏：每 ``tick_seconds`` 唤醒一次领到期任务）归 APScheduler
  ``AsyncIOScheduler`` + ``IntervalTrigger``，删手写
  ``while + wait_for(stop.wait, tick)`` 定时循环。
* 单一账本不造第二任务真相：APScheduler 只用默认内存 jobstore
  登记**一个** tick job，不落盘、不存任何业务任务；任务状态、
  到期、重试、死信仍全部在 ``local_jobs`` SQLite（LocalScheduler
  唯一宿主、宿主租约防双跑不变）。进程重启后 tick job 由 run()
  重建，到期任务从账本续上，不依赖 APScheduler 持久化。
* cron 表达式计算仍归 croniter（校验/匹配/到点，routines 唯一
  权威，含 DST fold 去重语义）；APScheduler 的 cron 型 trigger
  不进产品，避免第二套 cron 计算双跑分歧。本模块只做等间隔唤醒。
* fail-closed：间隔非法（<=0/NaN/inf）在构造期抛 ValueError；
  APScheduler 未装/启动失败由调用方 run() 上抛，绝不回落手写
  循环；tick 本身抛错经 job error 事件回调调用方停领并上抛，
  不被调度器吞掉假装还在跑。
* 不重叠不积压：``max_instances=1`` + ``coalesce=True``——单次
  tick 超过间隔时错过的唤醒合并为一次，与旧串行循环同语义
  （旧循环周期 = tick 时长 + 间隔；新触发为固定节奏 + 合并，
  领任务原子幂等、租约续期节流，差分测试覆盖）。
"""

from __future__ import annotations

import asyncio
import logging
import math
from datetime import datetime, timezone
from typing import Any, Awaitable, Callable, Dict, Optional

logger = logging.getLogger(__name__)

#: tick job 在 APScheduler 内的唯一 id（内存 jobstore，不落盘）。
TICK_JOB_ID = "jarvis.local_scheduler.tick"


class TickTrigger:
    """APScheduler 等间隔唤醒单出口（只唤醒，不存任务真相）。"""

    def __init__(
        self,
        interval_seconds: float,
        callback: Callable[[], Awaitable[Any]],
        *,
        on_error: Callable[[BaseException], None],
    ) -> None:
        interval = float(interval_seconds)
        if not math.isfinite(interval) or interval <= 0:
            raise ValueError(
                f"tick interval must be finite and > 0, got {interval_seconds!r}"
            )
        self.interval_seconds = interval
        self._callback = callback
        self._on_error = on_error
        self._scheduler: Any = None
        self._version = ""

    def start(self, loop: asyncio.AbstractEventLoop) -> None:
        """在给定事件循环上启动触发器；失败上抛（fail-closed）。

        首个 tick 立即触发（与旧手写循环「先 tick 后等」同语义：
        启动即回收/领到期任务，不等满一个间隔）。
        """
        if self._scheduler is not None:
            raise RuntimeError("timing trigger already started")
        # 函数级硬导入：未装即 ImportError 上抛，绝不回落手写循环。
        import apscheduler
        from apscheduler.events import EVENT_JOB_ERROR
        from apscheduler.schedulers.asyncio import AsyncIOScheduler
        from apscheduler.triggers.interval import IntervalTrigger

        self._version = str(getattr(apscheduler, "__version__", "") or "")
        scheduler = AsyncIOScheduler(
            event_loop=loop,
            timezone=timezone.utc,
            job_defaults={
                "max_instances": 1,
                "coalesce": True,
                # 错过唤醒（如事件循环被堵）仍补跑一次 tick 领到期
                # 任务；coalesce 保证只补一次不积压爆发。
                "misfire_grace_time": None,
            },
        )
        scheduler.add_listener(self._job_error, EVENT_JOB_ERROR)
        scheduler.add_job(
            self._callback,
            trigger=IntervalTrigger(seconds=self.interval_seconds),
            id=TICK_JOB_ID,
            replace_existing=True,
            next_run_time=datetime.now(timezone.utc),
        )
        scheduler.start()
        self._scheduler = scheduler

    def _job_error(self, event: Any) -> None:
        exc = getattr(event, "exception", None) or RuntimeError(
            "timing trigger tick failed without exception detail"
        )
        if isinstance(exc, asyncio.CancelledError):
            # 停机时 executor 取消在途 tick：正常收尾，不是 tick 故障，
            # 不登记错误、不把正常 stop 变成 run() 抛错。
            logger.debug("local scheduler tick cancelled (shutdown)")
            return
        logger.error("local scheduler tick failed: %s", exc, exc_info=exc)
        self._on_error(exc)

    def shutdown(self) -> None:
        scheduler, self._scheduler = self._scheduler, None
        if scheduler is not None:
            scheduler.shutdown(wait=False)

    @property
    def running(self) -> bool:
        return bool(self._scheduler is not None and self._scheduler.running)

    def status(self) -> Dict[str, Any]:
        """健康面只读状态（不另建真相，读 APScheduler 实况）。"""
        next_run: Optional[str] = None
        job_count = 0
        if self._scheduler is not None:
            jobs = self._scheduler.get_jobs()
            job_count = len(jobs)
            for job in jobs:
                if job.id == TICK_JOB_ID and job.next_run_time is not None:
                    next_run = job.next_run_time.isoformat()
        return {
            "engine": "apscheduler",
            "version": self._version,
            "running": self.running,
            "interval_seconds": self.interval_seconds,
            "job_count": job_count,
            "next_run_time": next_run,
        }


__all__ = ["TICK_JOB_ID", "TickTrigger"]
