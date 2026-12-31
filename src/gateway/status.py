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
* last_death_report —— 监管状态文件（``process_supervisor`` 的
  ``<state-dir>/<name>.json``）里的 ``last_death_report`` 路径所指的
  最近一份有效死亡报告（``death_report.validate_report()`` 通过，按
  ``died_at`` 取最新）；无有效报告时 unknown + 区分原因（记录的路径已
  失效 / 状态文件损坏不可读 / 从未发生），绝不凭空编一个链接。状态目录
  口径与监管侧同源（``process_supervisor.default_state_dir()``）。
"""

from __future__ import annotations
from src.common.atomic_write import load_json_file

import json
import logging
import os
import shutil
import time
from datetime import datetime
from pathlib import Path
from typing import Any

from fastapi import APIRouter, Depends, Request
from fastapi.responses import JSONResponse

from ..version import APP_VERSION
from src.common.data_paths import data_dir_or_default as _data_dir
from src.common.iso_time import parse_iso_datetime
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
    # schedule-check-d: running="false" read alive, container/secret
    # presentation rode, exception echoed raw. All judged.
    from src.common.scheduler_value import (
        count_or_zero, enabled_flag, name_list, queue_dict, stats_dict)

    try:
        running = enabled_flag(getattr(scheduler, "running", False))
        return {
            "status": "alive" if running else "stopped",
            "running": running,
            "registered_jobs": name_list(scheduler.registered_jobs()),
            "by_status": stats_dict(scheduler.stats()),
            "queue": queue_dict(scheduler.queue_status())
            if callable(getattr(scheduler, "queue_status", None)) else {},
            "dead_letters": count_or_zero(
                scheduler.dead_letter_count(), cap=10 ** 9),
        }
    except Exception as exc:  # noqa: BLE001 - 单源失败只污染本字段
        return _unknown(f"本地排程器状态读取失败：{type(exc).__name__}")


def _collect_queue(scheduler_section: dict[str, Any]) -> dict[str, Any]:
    """队列深度 = pending + retry_wait（排队中；running 是在跑，不计入）。"""
    if scheduler_section.get("status") == "unknown":
        return _unknown(
            "队列深度取自本地排程器统计；" + str(scheduler_section.get("reason", "排程器不可见。"))
        )
    try:
        from src.common.scheduler_value import (
            count_or_zero, queue_dict, stats_dict)

        by_status = stats_dict(scheduler_section.get("by_status"))
        depth = by_status.get("pending", 0) + by_status.get("retry_wait", 0)
        queue = queue_dict(scheduler_section.get("queue"))
        return {
            "status": "ok",
            "depth": depth,
            "by_status": by_status,
            "by_priority": queue.get("by_priority", {}),
            "active": count_or_zero(queue.get("active"), cap=10 ** 9),
            "max_queue": count_or_zero(queue.get("max_queue"), cap=10 ** 9),
            "critical_reserve": count_or_zero(
                queue.get("critical_reserve"), cap=10 ** 9),
        }
    except Exception as exc:  # noqa: BLE001 - 单源失败只污染本字段
        return _unknown(f"队列深度计算失败：{type(exc).__name__}")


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
    from ..common.health_value import judged_disk_usage

    used_percent, _free_gb = judged_disk_usage(usage)
    if used_percent < 0:
        # Zero/garbage total read 0% "ok" (disk-check-b).
        return _unknown("磁盘用量读数不可用（总量为零或不一致）。")
    return {
        "status": "degraded"
        if used_percent >= _DISK_DEGRADED_USAGE * 100 else "ok",
        "path": str(path),
        "total_bytes": usage.total,
        "used_bytes": usage.used,
        "free_bytes": usage.free,
        "used_percent": used_percent,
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


def _supervisor_state_dir() -> Path:
    """监管状态文件目录：与监管侧同口径（``process_supervisor.default_state_dir``）。

    显式 env ``JARVIS_SUPERVISOR_STATE_DIR`` > ``JARVIS_WORKSPACE_ROOT/run/supervisor``
    > 系统临时目录 ``tmp/jarvis-supervisor``。测试用 env 指到 tmp 目录。
    """
    from ..workers.process_supervisor import default_state_dir

    return default_state_dir()


def _parse_iso8601(value: Any) -> datetime | None:
    """解析 ISO 8601 时间串（报告的 ``died_at``）；解析失败返回 None。

    与 ``death_report._parse_iso`` 同口径（iso_time 单出口）。
    """
    if not value or not isinstance(value, str):
        return None
    try:
        return parse_iso_datetime(value)
    except ValueError:
        return None


def _collect_last_death_report() -> dict[str, Any]:
    """最近死亡报告：读监管状态文件的 ``last_death_report``，取最新一份有效报告。

    扫描状态目录全部 ``*.json``（跳过 ``.tmp-*`` 临时文件与隐藏文件）：
    * 路径存在、可读且 ``validate_report() == []`` 的报告为候选；按报告
      ``died_at``（解析失败则按报告文件 mtime）取最新一份，返回 ok；
    * 无候选时 unknown + 区分原因：记录的路径已失效（状态文件有记录但
      文件不存在/不可读/校验失败）/ 状态文件损坏不可读 / 从未发生
      （状态文件齐全但 ``last_death_report`` 均为空，或根本无状态文件）；
    * 状态目录本身不可读亦 unknown。
    全程不抛异常——单源失败只污染本字段（``collect_status`` 另有兜底）。
    """
    try:
        from ..observability.death_report import validate_report
    except Exception as exc:  # noqa: BLE001 - 单源失败只污染本字段
        return _unknown(f"死亡报告校验模块加载失败：{type(exc).__name__}: {exc}")

    try:
        state_dir = _supervisor_state_dir()
    except Exception as exc:  # noqa: BLE001 - 单源失败只污染本字段
        return _unknown(f"监管状态目录定位失败：{type(exc).__name__}: {exc}")

    try:
        entries = list(state_dir.iterdir())
    except FileNotFoundError:
        return _unknown(
            "尚无死亡报告：监管状态目录不存在（尚无被监管程序终止过）。"
        )
    except OSError as exc:  # noqa: BLE001 - 单源失败只污染本字段
        return _unknown(f"监管状态目录不可读：{type(exc).__name__}: {exc}")

    candidates: list[tuple[float, dict[str, Any]]] = []
    saw_state_file = False
    saw_corrupt_state = False
    saw_stale_path = False
    for entry in entries:
        name = entry.name
        if not name.endswith(".json") or name.startswith(".") or ".tmp-" in name:
            continue
        try:
            state = load_json_file(entry)
        except (OSError, ValueError):
            saw_corrupt_state = True
            continue
        if not isinstance(state, dict):
            saw_corrupt_state = True
            continue
        saw_state_file = True
        recorded = state.get("last_death_report")
        if not recorded:
            continue
        report_path = Path(str(recorded))
        try:
            report = load_json_file(report_path)
        except (OSError, ValueError):
            saw_stale_path = True
            continue
        if validate_report(report):
            saw_stale_path = True
            continue
        died = _parse_iso8601(report.get("died_at"))
        if died is not None:
            sort_key = died.timestamp()
        else:
            try:
                sort_key = report_path.stat().st_mtime
            except OSError:
                sort_key = 0.0
        candidates.append(
            (
                sort_key,
                {
                    "status": "ok",
                    "path": str(report_path),
                    "name": report.get("name"),
                    "pid": report.get("pid"),
                    "report_id": report.get("report_id"),
                    "schema_version": report.get("schema_version"),
                    "died_at": report.get("died_at"),
                    "diagnosis": report.get("diagnosis") or {},
                },
            )
        )

    if candidates:
        candidates.sort(key=lambda item: item[0])
        return candidates[-1][1]
    if saw_stale_path:
        return _unknown(
            "最近死亡报告已失效：监管状态文件记录的报告路径不存在、不可读或"
            "校验未通过（报告文件可能已被清理）。"
        )
    if saw_corrupt_state:
        return _unknown("监管状态文件损坏不可读，无法确认最近死亡报告。")
    if saw_state_file:
        return _unknown(
            "尚无死亡报告：被监管程序尚未终止过（状态文件齐全，"
            "last_death_report 均为空）。"
        )
    return _unknown(
        "尚无死亡报告：监管状态目录下无状态文件（尚无被监管程序运行过）。"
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
