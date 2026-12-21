"""成本异常每日扫描作业（CAP-18）：判定/暂停仍归既有唯一权威。

缺口核销：``scan_and_pause`` 此前只有手动 POST 入口，无人值守时
花费突增不会被发现。本模块只补周期触发：每日一跑（低优先级、
slot 派生 job_key 单例链，同 heartbeat 口径），判定走
``src/ai/cost_anomaly.py``（TS 核心唯一判定），暂停走 ops 单账本，
本模块不造第二判定、不造第二暂停状态。先排下一日再扫描，扫描
失败进重试/死信也不断链；核心不可用时 scan_and_pause 如实抛错
（fail-closed，一个也不暂停），不静默吞。
"""
from __future__ import annotations

import asyncio
import logging
from datetime import datetime, timezone
from typing import Any, Dict

from src.tasks.local_scheduler import LocalScheduler

logger = logging.getLogger(__name__)

COST_ANOMALY_JOB = "jarvis.cost_anomaly.daily"
COST_ANOMALY_KEY_PREFIX = "jarvis.cost_anomaly.daily"
INTERVAL_SECONDS = 24 * 3600.0


def _slot(now: datetime) -> int:
    aware = now if now.tzinfo is not None else now.replace(
        tzinfo=timezone.utc)
    return int(aware.timestamp() // INTERVAL_SECONDS)


def _job_key(slot: int) -> str:
    return f"{COST_ANOMALY_KEY_PREFIX}:{slot}"


def _next_slot(now: datetime) -> tuple[int, datetime]:
    slot = _slot(now) + 1
    run_at = datetime.fromtimestamp(
        slot * INTERVAL_SECONDS, tz=timezone.utc).replace(tzinfo=None)
    naive_now = now if now.tzinfo is None else now.astimezone(
        timezone.utc).replace(tzinfo=None)
    while run_at <= naive_now:
        slot += 1
        run_at = datetime.fromtimestamp(
            slot * INTERVAL_SECONDS, tz=timezone.utc).replace(tzinfo=None)
    return slot, run_at


def _usage_rows():
    from src.ai.ops_console import _default_usage_rows
    return _default_usage_rows()


def _scan_and_pause(rows):
    from src.ai.cost_anomaly import scan_and_pause
    return scan_and_pause(rows, actor="cost_anomaly_daily")


async def cost_anomaly_daily(
    scheduler: LocalScheduler, **_: Any
) -> Dict[str, Any]:
    """跑一次成本异常扫描并自续排下一日（先排后跑，不断链）。"""
    slot, run_at = _next_slot(scheduler.now())
    await scheduler.enqueue_async(
        COST_ANOMALY_JOB,
        run_at=run_at,
        job_key=_job_key(slot),
        payload={},
        priority="low",
    )
    try:
        report = await asyncio.to_thread(
            lambda: _scan_and_pause(_usage_rows()))
    except Exception as exc:  # noqa: BLE001 - 失败进死信，不能静默
        logger.exception("成本异常每日扫描失败：%s", exc)
        scheduler.audit_event(
            "local_scheduler.cost_anomaly.daily",
            "error",
            {"error": str(exc), "scheduler_owner": scheduler.owner},
        )
        raise
    summary = {
        "tier": report.get("tier", ""),
        "anomalies": len(report.get("anomalies") or []),
        "actions": report.get("actions") or [],
        "next_run_at": run_at.isoformat(),
    }
    scheduler.audit_event(
        "local_scheduler.cost_anomaly.daily",
        "success",
        {**summary, "scheduler_owner": scheduler.owner},
    )
    return summary


def seed_cost_anomaly(scheduler: LocalScheduler) -> int:
    """播种单例链：收敛存量重复链，首跑排下一 slot（避启动突发）。"""
    slot, run_at = _next_slot(scheduler.now())
    result = scheduler.converge_singleton_job(
        COST_ANOMALY_JOB,
        seed_job_key=_job_key(slot),
        seed_run_at=run_at,
        seed_payload={},
        priority="low",
    )
    return int(result["job_id"])


def _make_cost_anomaly_handler(scheduler: LocalScheduler):
    async def handler(**payload: Any) -> Dict[str, Any]:
        return await cost_anomaly_daily(scheduler, **payload)
    return handler
