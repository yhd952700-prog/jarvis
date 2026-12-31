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

判定（间隔 finite 且 >0 门、已启动守卫、job_defaults /
replace_existing / 首 tick 立即触发的启动计划、version 来源
回落、job error 分类、shutdown 计划、running 裁定、status
形状与 next_run 选取）归 TS 唯一权威
``sidecar/src/tick-trigger-judgement.ts``（IPC
``scheduler.tick_trigger``，global_legacy 信封，175A），
Python 旧判定已删。本模块只做薄适配：按旧求值序提取 typed
facts（探针异常有无、数值事实、真值、逐 job 标记）送 TS
裁定，探针异常按 TS 选定的来源本地重抛；float() / getattr /
真值 / isinstance / isoformat 探针、APScheduler 本体、callback
与 on_error 留 Python 数据面，version / next_run / 错误原文
不进 IPC 本地回填。核心不可用 fail-closed 抛错，绝不本地
编造间隔、计划或 status。
"""

from __future__ import annotations

import asyncio
import logging
from datetime import datetime, timezone
from typing import Any, Awaitable, Callable, Dict

from src.dual_engine import tick_trigger_judgement as _contract

logger = logging.getLogger(__name__)

#: tick job 在 APScheduler 内的唯一 id（内存 jobstore，不落盘）。
TICK_JOB_ID = "jarvis.local_scheduler.tick"


def _judge(method, params):
    """One judgement call to the TS sole authority; fail closed.

    The verdict is reconciled against the staged facts
    (cron_value.judged_tick_verdict) before any backfill: a
    tampered verdict cannot accept a bad interval, swallow a
    tick error, fake running, or ride garbage into status.
    """
    from src.common.cron_value import judged_tick_verdict

    verdict = _contract.judge(method, params)
    facts = dict(params)
    if method == "interval":
        fact = params.get("value") or {}
        kind = fact.get("kind") if type(fact) is dict else None
        facts["value"] = (
            fact.get("value") if kind == "float"
            else float("nan") if kind == "nan"
            else float("inf") if kind == "inf"
            else float("-inf") if kind == "neg_inf" else None)
    judged = judged_tick_verdict(method, verdict, facts)
    if judged is None:
        raise RuntimeError(
            "tick trigger core returned an invalid verdict "
            "(fail-closed)")
    return judged


def _err(exc):
    return type(exc).__name__ if exc is not None else None


def _float_fact(value):
    if value != value:
        return {"kind": "nan"}
    if value == float("inf"):
        return {"kind": "inf"}
    if value == float("-inf"):
        return {"kind": "neg_inf"}
    return {"kind": "float", "value": value}


def _raise_verdict(verdict, sources):
    if verdict.get("action") == "raise":
        raise sources[verdict["source"]]


class TickTrigger:
    """APScheduler 等间隔唤醒单出口（只唤醒，不存任务真相）。"""

    def __init__(
        self,
        interval_seconds: float,
        callback: Callable[[], Awaitable[Any]],
        *,
        on_error: Callable[[BaseException], None],
    ) -> None:
        if not callable(callback) or not callable(on_error):
            raise TypeError("tick callback and on_error must be callable")
        float_exc = None
        interval = None
        try:
            if type(interval_seconds) in (int, float, bool):
                interval = float(interval_seconds)
            elif type(interval_seconds) is str \
                    and len(interval_seconds) <= 64:
                interval = float(interval_seconds)
            else:
                raise TypeError("tick interval must be a number")
        except BaseException as exc:  # probe outcome; TS selects
            float_exc = exc
        verdict = _judge("interval", {
            "float_error": _err(float_exc),
            "value": _float_fact(interval) if float_exc is None else None,
        })
        _raise_verdict(verdict, {"float": float_exc})
        if verdict.get("action") == "raise_value":
            raise ValueError(
                "tick interval must be finite and > 0")
        self.interval_seconds = float(verdict["interval"])
        self._callback = callback
        self._on_error = on_error
        self._scheduler: Any = None
        self._version = ""

    def start(self, loop: asyncio.AbstractEventLoop) -> None:
        """在给定事件循环上启动触发器；失败上抛（fail-closed）。

        首个 tick 立即触发（与旧手写循环「先 tick 后等」同语义：
        启动即回收/领到期任务，不等满一个间隔）。
        """
        plan = _judge("start_plan", {
            "scheduler_present": self._scheduler is not None,
        })
        if plan.get("action") == "raise_already_started":
            raise RuntimeError("timing trigger already started")
        # 函数级硬导入：未装即 ImportError 上抛，绝不回落手写循环。
        import apscheduler
        from apscheduler.events import EVENT_JOB_ERROR
        from apscheduler.schedulers.asyncio import AsyncIOScheduler
        from apscheduler.triggers.interval import IntervalTrigger

        version_exc = None
        raw_version = None
        version_truthy = False
        try:
            raw_version = getattr(apscheduler, "__version__", "")
            version_truthy = bool(raw_version)
        except BaseException as exc:  # probe outcome; TS selects
            version_exc = exc
        verdict = _judge("version_source", {
            "version_error": _err(version_exc),
            "truthy": version_truthy,
        })
        _raise_verdict(verdict, {"version": version_exc})
        self._version = (
            raw_version
            if verdict.get("source") == "version"
            and type(raw_version) is str and len(raw_version) <= 64
            else ""
        )
        scheduler = AsyncIOScheduler(
            event_loop=loop,
            timezone=timezone.utc,
            job_defaults=plan["job_defaults"],
        )
        scheduler.add_listener(self._job_error, EVENT_JOB_ERROR)
        scheduler.add_job(
            self._callback,
            trigger=IntervalTrigger(seconds=self.interval_seconds),
            id=TICK_JOB_ID,
            replace_existing=plan["replace_existing"],
            next_run_time=(
                datetime.now(timezone.utc)
                if plan.get("next_run") == "now_utc" else None
            ),
        )
        scheduler.start()
        self._scheduler = scheduler

    def _job_error(self, event: Any) -> None:
        exc_probe = None
        raw_exc = None
        truthy = False
        is_cancelled = False
        try:
            raw_exc = getattr(event, "exception", None)
            truthy = bool(raw_exc)
            if truthy:
                is_cancelled = isinstance(raw_exc, asyncio.CancelledError)
        except BaseException as exc:  # probe outcome; TS selects
            exc_probe = exc
        verdict = _judge("job_error", {
            "exception_error": _err(exc_probe),
            "truthy": truthy,
            "is_cancelled": is_cancelled,
        })
        _raise_verdict(verdict, {"exception": exc_probe})
        if verdict.get("action") == "ignore_cancelled":
            # 停机时 executor 取消在途 tick：正常收尾，不是 tick 故障，
            # 不登记错误、不把正常 stop 变成 run() 抛错。
            logger.debug("local scheduler tick cancelled (shutdown)")
            return
        if verdict.get("action") == "synthesize":
            exc = RuntimeError(
                "timing trigger tick failed without exception detail"
            )
        else:
            exc = raw_exc
        logger.error("local scheduler tick failed: %s", exc, exc_info=exc)
        self._on_error(exc)

    def shutdown(self) -> None:
        plan = _judge("shutdown_plan", {
            "scheduler_present": self._scheduler is not None,
        })
        scheduler, self._scheduler = self._scheduler, None
        if plan.get("action") == "shutdown":
            scheduler.shutdown(wait=False)

    @property
    def running(self) -> bool:
        running_exc = None
        running_truthy = False
        if self._scheduler is not None:
            try:
                running_truthy = bool(self._scheduler.running)
            except BaseException as exc:  # probe outcome; TS selects
                running_exc = exc
        verdict = _judge("running", {
            "running_error": _err(running_exc),
            "scheduler_present": self._scheduler is not None,
            "running_truthy": running_truthy,
        })
        _raise_verdict(verdict, {"running": running_exc})
        return bool(verdict["running"])

    def status(self) -> Dict[str, Any]:
        """健康面只读状态（不另建真相，读 APScheduler 实况）。"""
        scheduler = self._scheduler
        jobs_exc = None
        job_probe_exc = None
        job_facts = []
        iso_texts = []
        if scheduler is not None:
            try:
                jobs = scheduler.get_jobs()
                if len(jobs) > 10000:
                    raise RuntimeError("too many scheduler jobs")
            except BaseException as exc:  # probe outcome; TS selects
                jobs_exc = exc
            if jobs_exc is None:
                try:
                    for job in jobs:
                        id_is_tick = type(job.id) is str \
                            and job.id == TICK_JOB_ID
                        next_run = job.next_run_time
                        next_run_present = next_run is not None
                        iso = (next_run.isoformat()
                               if id_is_tick and next_run_present
                               else None)
                        if iso is not None and (
                                type(iso) is not str or len(iso) > 64):
                            raise RuntimeError("bad next_run_time")
                        iso_texts.append(iso)
                        job_facts.append({
                            "id_is_tick": id_is_tick,
                            "next_run_present": next_run_present,
                        })
                except BaseException as exc:  # probe outcome; TS selects
                    job_probe_exc = exc
        running_exc = None
        running_truthy = False
        if scheduler is not None and jobs_exc is None \
                and job_probe_exc is None:
            try:
                running_truthy = bool(scheduler.running)
            except BaseException as exc:  # probe outcome; TS selects
                running_exc = exc
        verdict = _judge("status", {
            "jobs_error": _err(jobs_exc),
            "job_probe_error": _err(job_probe_exc),
            "running_error": _err(running_exc),
            "scheduler_present": scheduler is not None,
            "running_truthy": running_truthy,
            "version_truthy": bool(self._version),
            "interval": self.interval_seconds,
            "jobs": job_facts,
        })
        _raise_verdict(verdict, {
            "jobs": jobs_exc,
            "job_probe": job_probe_exc,
            "running": running_exc,
        })
        next_run_index = verdict["next_run_index"]
        return {
            "engine": verdict["engine"],
            "version": (
                self._version
                if verdict.get("version_source") == "version"
                and type(self._version) is str
                and len(self._version) <= 64 else ""
            ),
            "running": bool(verdict["running"]),
            "interval_seconds": float(verdict["interval_seconds"]),
            "job_count": verdict["job_count"],
            "next_run_time": (
                iso_texts[next_run_index]
                if next_run_index is not None else None
            ),
        }


__all__ = ["TICK_JOB_ID", "TickTrigger"]
