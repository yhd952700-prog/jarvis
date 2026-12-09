"""系统自生成运行状态（Phase 4 status 线）—— ``GET /v1/status``。

现状问题：版本、uptime、队列、最近备份、健康等运行状态散在各处手填表格
与日志里，读数靠人抄、会过期、会编错。本模块改成系统自生成：一个只读
端点实时汇总同一份状态，CLI（``python -m src.cli status``）输出同一份
状态的人读版。

诚实边界（与 ``/v1/health``、``/v1/ready``、``/v1/metrics`` 相同的铁律）：
* 每一项必须有真实数据源（读内存态 / 审计库 / 备份记录 / 死亡报告文件），
  禁止写死、禁止手填模板；
* 取不到的数据源明确标 ``unknown`` 并写原因，不伪装——端点本身仍返回
  200，unknown 只出现在对应字段里；
* 采集全部在探针线程池里跑（沿用 ``health.py`` 的 ``_run_probe``），带硬
  超时；超时走 ``_busy_response`` 的统一 503 四字段，绝不拖住事件循环。

字段名复用约定：
* ``version`` / ``uptime_seconds`` / ``timestamp`` / ``service`` 与
  ``/v1/metrics``（``health.py``）同名同义；
* ``rate_limit.active_buckets`` 沿用 ``/v1/metrics`` 的
  ``components.rate_limiter.active_buckets`` 口径；
* 与并行的 metrics 线（``/v1/metrics``）如有字段重叠，以 metrics 线的
  字段名为准、只引用不重定义——本模块不碰对方文件。

数据源一览：
* gateway —— 本进程（pid + ``health._PROCESS_START`` 起算的 uptime）。
* runners —— 本进程托管的 LocalScheduler（``app.state.local_scheduler_host``）
  即作业执行器：running / registered_jobs / by_status / dead_letters。
  库内没有字面名为 Runner 的注册表；未托管时如实 unknown（独立
  ``jarvis-scheduler`` 进程的队列不在本进程可见范围，与
  ``/v1/scheduler/stats`` 同口径）。
* queue —— ``scheduler.stats()`` 里 ``pending`` + ``retry_wait`` 之和
  （排队中；在跑的 running 不计入队列深度）；未托管时 unknown。
* last_successful_backup —— ``src.backup.auto_backup.auto_backup_status``，
  只认 COMPLETED / VERIFIED 的最近一次；从未备过时 unknown，不编假时间。
* disk —— ``shutil.disk_usage``（数据目录）；used >= 90% 标 degraded。
* rate_limit —— ``get_rate_limiter()`` 的活动桶数。
* last_death_report —— 库内**没有**死亡报告存储（基底全库 grep 无
  death-report 数据源；并行的 deathreport 线尚未落盘），恒为 unknown +
  原因 + ``url: null``。deathreport 线落盘后由后续工作接线，绝不在此
  凭空编一个链接。
"""

from __future__ import annotations

import logging
import os
import shutil
import time
from pathlib import Path
from typing import Any

from fastapi import APIRouter, Depends, Request
from fastapi.responses import JSONResponse

from ..version import APP_VERSION
from .health import (
    _PROCESS_START,
    ProbeTimeout,
    _busy_response,
    _run_probe,
)
from .policy import require_human_principal

logger = logging.getLogger("jarvis.gateway.status")

status_router = APIRouter(prefix="/v1", tags=["status"])

#: 磁盘 used 占比达到该值即标 degraded（与 src/cli/health_commands.py
#: 的 _DISK_DEGRADED_USAGE 同口径：测量是真实的，阈值是运维选择）。
_DISK_DEGRADED_USAGE = 0.90

#: 采集硬超时（秒）。备份目录扫描可能涉及磁盘 I/O，比纯内存探针宽松，
#: 但仍有界；超时按统一 503 快速失败，不拖事件循环。
_STATUS_PROBE_TIMEOUT_SECONDS = 10.0


def _unknown(reason: str) -> dict[str, Any]:
    """取不到数据源时的统一形状：状态 unknown + 原因，不伪装。"""
    return {"status": "unknown", "reason": reason}


def _data_dir() -> Path:
    """数据根目录，与备份页（``src/gateway/a2a.py``）同口径。"""
    from ..common.data_paths import data_root

    root = data_root()
    return Path(root) if root else Path("data")


def _collect_gateway() -> dict[str, Any]:
    """本进程存活态：能回这个请求本身即 alive；uptime 用进程启动时刻算。"""
    return {
        "status": "alive",
        "pid": os.getpid(),
        "started_at": _PROCESS_START,
        "uptime_seconds": round(time.time() - _PROCESS_START, 1),
    }


def _collect_scheduler(app: Any) -> dict[str, Any]:
    """本地排程器（作业执行器）存活态；未托管时 unknown。"""
    host = getattr(app.state, "local_scheduler_host", None) if app is not None else None
    scheduler = getattr(host, "scheduler", None) if host is not None else None
    if scheduler is None:
        return _unknown(
            "本进程未托管本地排程器（生产部署由独立 jarvis-scheduler 进程运行），"
            "执行器存活态与队列不在本进程可见范围。"
        )
    try:
        return {
            "status": "alive" if bool(getattr(scheduler, "running", False)) else "stopped",
            "running": bool(getattr(scheduler, "running", False)),
            "registered_jobs": list(scheduler.registered_jobs()),
            "by_status": dict(scheduler.stats()),
            "dead_letters": int(scheduler.dead_letter_count()),
        }
    except Exception as exc:  # noqa: BLE001 - 单源失败只污染本字段
        return _unknown(f"本地排程器状态读取失败：{type(exc).__name__}: {exc}")


def _collect_queue(scheduler_section: dict[str, Any]) -> dict[str, Any]:
    """队列深度 = pending + retry_wait（排队中；running 是在跑，不计入）。"""
    if scheduler_section.get("status") == "unknown":
        return _unknown(
            "队列深度取自本地排程器统计；" + str(scheduler_section.get("reason", "排程器不可见。"))
        )
    try:
        by_status = scheduler_section.get("by_status") or {}
        depth = int(by_status.get("pending", 0)) + int(by_status.get("retry_wait", 0))
        return {
            "status": "ok",
            "depth": depth,
            "by_status": dict(by_status),
        }
    except Exception as exc:  # noqa: BLE001 - 单源失败只污染本字段
        return _unknown(f"队列深度计算失败：{type(exc).__name__}: {exc}")


def _collect_last_backup() -> dict[str, Any]:
    """最近一次成功备份；从未备过时 unknown，不编假时间。"""
    try:
        from ..backup.auto_backup import auto_backup_status

        result = auto_backup_status(_data_dir())
    except Exception as exc:  # noqa: BLE001 - 单源失败只污染本字段
        return _unknown(f"备份记录读取失败：{type(exc).__name__}: {exc}")
    latest = result.get("latest")
    if latest is None:
        return _unknown(
            "尚未有一次已完成的自动备份（每日自动备份在本地时间 03:00 跑）。"
        )
    return {
        "status": "ok",
        "backup_id": latest.get("backup_id"),
        "timestamp": latest.get("timestamp"),
        "timestamp_text": latest.get("timestamp_text"),
        "size_bytes": latest.get("size_bytes"),
        "encrypted": latest.get("encrypted"),
        "backup_dir": result.get("backup_dir"),
        "backup_count": result.get("backup_count", 0),
    }


def _collect_disk() -> dict[str, Any]:
    """数据目录所在磁盘用量；used >= 90% 标 degraded（阈值是运维选择）。"""
    try:
        path = _data_dir()
        usage = shutil.disk_usage(str(path))
    except Exception as exc:  # noqa: BLE001 - 单源失败只污染本字段
        return _unknown(f"磁盘用量读取失败：{type(exc).__name__}: {exc}")
    used_fraction = (usage.used / usage.total) if usage.total else 0.0
    return {
        "status": "degraded" if used_fraction >= _DISK_DEGRADED_USAGE else "ok",
        "path": str(path),
        "total_bytes": usage.total,
        "used_bytes": usage.used,
        "free_bytes": usage.free,
        "used_percent": round(used_fraction * 100, 1),
    }


def _collect_rate_limit() -> dict[str, Any]:
    """限流态：沿用 /v1/metrics 的 active_buckets 口径。"""
    try:
        from .rate_limiter import get_rate_limiter

        limiter = get_rate_limiter()
        buckets = getattr(limiter, "_buckets", None)
        active = len(buckets) if buckets is not None else 0
    except Exception as exc:  # noqa: BLE001 - 单源失败只污染本字段
        return _unknown(f"限流器状态读取失败：{type(exc).__name__}: {exc}")
    return {"status": "ok", "active_buckets": active}


def _collect_last_death_report() -> dict[str, Any]:
    """最近死亡报告：库内无死亡报告存储，恒 unknown + 原因，不编链接。

    并行的 deathreport 线落盘后，在此接线其真实存储（读死亡报告文件），
    在此之前绝不凭空编一个 url。
    """
    return _unknown(
        "库内没有死亡报告存储（deathreport 线尚未落盘），无法给出最近死亡报告链接。"
    )


def collect_status(app: Any = None) -> dict[str, Any]:
    """汇总一份运行状态；每个字段独立防御，单源失败只污染本字段。

    ``app`` 为网关 FastAPI 应用（取 ``app.state.local_scheduler_host``）；
    CLI 本进程调用时可传 None，此时 runners/queue 按未托管报 unknown。
    本函数永不抛异常：连顶层汇总本身失败也返回带 unknown 字段的字典。
    """
    sections: dict[str, Any] = {}
    for key, fn in (
        ("gateway", _collect_gateway),
        ("runners", lambda: _collect_scheduler(app)),
        ("last_successful_backup", _collect_last_backup),
        ("disk", _collect_disk),
        ("rate_limit", _collect_rate_limit),
        ("last_death_report", _collect_last_death_report),
    ):
        try:
            sections[key] = fn()
        except Exception as exc:  # noqa: BLE001 - 汇总本身永不崩
            logger.warning("status section %s failed: %s", key, exc, exc_info=True)
            sections[key] = _unknown(f"采集失败：{type(exc).__name__}: {exc}")
    try:
        sections["queue"] = _collect_queue(sections["runners"])
    except Exception as exc:  # noqa: BLE001 - 汇总本身永不崩
        sections["queue"] = _unknown(f"采集失败：{type(exc).__name__}: {exc}")

    unknown_fields = sorted(
        key for key, value in sections.items()
        if isinstance(value, dict) and value.get("status") == "unknown"
    )
    return {
        "service": "jarvis-gateway",
        "version": APP_VERSION,
        "timestamp": time.time(),
        # 字段名与 /v1/metrics 同名同义（health.py 的 _PROCESS_START 起算）。
        "uptime_seconds": round(time.time() - _PROCESS_START, 1),
        "status": "ok",
        "unknown_fields": unknown_fields,
        **sections,
    }


@status_router.get(
    "/status",
    dependencies=[Depends(require_human_principal)],
)
async def system_status(request: Request) -> JSONResponse:
    """系统自生成运行状态（只读，需人类主体鉴权）。

    鉴权口径与 ``/v1/observability/metrics``、``/v1/ready/subsystems``
    一致：任何已登录人类可读，未带令牌一律 401。采集在探针线程池里跑，
    超时快速返回统一 503（``_busy_response``），不拖事件循环。
    """
    trace_id = request.headers.get("X-Trace-ID", "unknown")
    try:
        payload = await _run_probe(
            lambda: collect_status(request.app),
            timeout=_STATUS_PROBE_TIMEOUT_SECONDS,
        )
    except ProbeTimeout as exc:
        return _busy_response("运行状态采集", trace_id, str(exc))
    except Exception as exc:  # noqa: BLE001 - 采集自身出错也必须如实报
        return _busy_response("运行状态采集", trace_id, f"{type(exc).__name__}: {exc}")
    return JSONResponse(content=payload, status_code=200)
