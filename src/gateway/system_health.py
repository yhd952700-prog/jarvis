"""宿主健康面（``GET /v1/system/health``，B15）。

``/v1/health``（存活）、``/v1/ready``（就绪）、``/v1/metrics``（密钥/限流）
都没有宿主资源数：控制台健康条要的 CPU / 内存 / 磁盘 / 网关状态一直
没有 HTTP 出口。本模块只补这一个端点，探针本身不动。

返回（**恰好**这些字段，不多不少）::

    {
      "cpu_percent": float,        # 全机 CPU 使用率（0–100）
      "memory_percent": float,     # 全机内存使用率（0–100）
      "disk_used_percent": float,  # 数据目录所在盘已用占比（0–100）
      "disk_free_gb": float,       # 同盘剩余空间（GiB）
      "gateway_status": "ok" | "degraded",
      "gateway_port": int,         # 实际监听端口
      "uptime_seconds": float,     # 进程已运行秒数
      "sidecar": {...},            # 双引擎 supervisor 真状态快照
    }

双引擎 sidecar 状态与手动重启也走本模块（前端设置健康行唯一出口）：
``sidecar`` 是 ``dual_engine.default_sidecar_status()`` 原样快照
（未启动如实报 not_started，绝不伪造 ok）；手动重启
``POST /v1/system/sidecar/restart`` 是急停锁定/重启预算耗尽后唯一
恢复路（自动恢复只管崩溃 backoff，永不静默 respawn）。
本 router 在 main.py 以人类主体门挂载。

测量方法（全部是真实测量，绝不写死数）
--------------------------------------
* CPU / 内存：``psutil`` 可导入时用它；否则读 ``/proc/stat``（两次采样
  求差，0.1 秒间隔）与 ``/proc/meminfo``。两种路都失败时返回 ``-1.0``
  并在日志里记原因，绝不编一个看似合理的数。
* 磁盘：``shutil.disk_usage`` 量**数据目录**所在盘（与 ``__main__`` 的
  启动前磁盘检查同一口径），不是根盘 ``/``。
* 端口：启动器把最终端口写进数据目录的 ``gateway.port``（``__main__``
  定：顺延后的真实端口一定落在这里）；读不到时回落 ``$PORT``，再回落
  默认 8080。
* 运行时长：``health._PROCESS_START``（与 ``/v1/metrics`` 的
  ``uptime_seconds`` 同源）。
* 网关状态：复用 ``/v1/ready`` 的同一组就绪检查
  （``health._readiness_payload_sync``）：总体 ``ready`` → ``ok``，其余
  → ``degraded``。就绪采集走探针线程池、2 秒硬超时，10 秒缓存——健康条
  高频轮询时不至于每次都重跑全套就绪检查；超时或采集异常时如实报
  ``degraded``，不把\"查不到\"说成 \"ok\"。
"""

from __future__ import annotations

import logging
import os
import shutil
import time
from pathlib import Path
from typing import Any, Dict, Optional, Tuple

from fastapi import APIRouter, HTTPException, Request

from .health import (
    _PROCESS_START,
    _readiness_payload_sync,
    _run_probe,
    ProbeTimeout,
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/v1/system", tags=["system-health"])

#: 就绪态缓存秒数：健康条轮询高频，10 秒内的重复请求共用一次就绪采集。
_READINESS_CACHE_TTL_S = 10.0

#: psutil 不可用时 /proc/stat 两次采样的间隔（秒）。
_PROC_STAT_INTERVAL_S = 0.1

#: 任一测量不可用时的标记值（调用方据此知道\"没测到\"，而不是 0%）。
_UNAVAILABLE = -1.0

_readiness_cache: Dict[str, Any] = {"at": 0.0, "status": "degraded"}


# ─── CPU / 内存 ────────────────────────────────────────────────


def _cpu_memory_via_psutil() -> Optional[Tuple[float, float]]:
    """psutil 路：返回 ``(cpu_percent, memory_percent)``，不可用时 None。"""
    try:
        import psutil
    except Exception:  # noqa: BLE001 - 没装 psutil 是正常态，走 /proc 回退
        return None
    try:
        # interval=0.1：阻塞式采样，第一次调用也不返回 0.0；0.1 秒对一个
        # 非探针端点可接受（/v1/system/health 不是 k8s 探针）。
        cpu = float(psutil.cpu_percent(interval=_PROC_STAT_INTERVAL_S))
        memory = float(psutil.virtual_memory().percent)
        return cpu, memory
    except Exception as exc:  # noqa: BLE001 - psutil 读失败就回退，不编数
        logger.warning("system health: psutil read failed: %s", exc)
        return None


def _read_proc_stat_cpu() -> Optional[Tuple[int, int]]:
    """读一次 /proc/stat：返回 ``(总 jiffies, 空闲 jiffies)``。"""
    try:
        with open("/proc/stat", "r", encoding="utf-8") as fh:
            line = fh.readline()
    except OSError:
        return None
    parts = line.split()
    if len(parts) < 5 or parts[0] != "cpu":
        return None
    try:
        values = [int(p) for p in parts[1:]]
    except ValueError:
        return None
    total = sum(values)
    # idle + iowait（第 4、5 列）都算空闲。
    idle = values[3] + (values[4] if len(values) > 4 else 0)
    return total, idle


def _cpu_via_proc() -> float:
    """两次 /proc/stat 采样求 CPU 使用率；测不到返回 _UNAVAILABLE。"""
    first = _read_proc_stat_cpu()
    if first is None:
        return _UNAVAILABLE
    time.sleep(_PROC_STAT_INTERVAL_S)
    second = _read_proc_stat_cpu()
    if second is None:
        return _UNAVAILABLE
    total_delta = second[0] - first[0]
    idle_delta = second[1] - first[1]
    if total_delta <= 0:
        return _UNAVAILABLE
    return round(max(0.0, min(100.0, 100.0 * (1.0 - idle_delta / total_delta))), 1)


def _memory_via_proc() -> float:
    """读 /proc/meminfo 求内存使用率；测不到返回 _UNAVAILABLE。"""
    try:
        total = available = None
        with open("/proc/meminfo", "r", encoding="utf-8") as fh:
            for line in fh:
                key, _, rest = line.partition(":")
                key = key.strip()
                if key == "MemTotal":
                    total = int(rest.split()[0])
                elif key == "MemAvailable":
                    available = int(rest.split()[0])
                if total is not None and available is not None:
                    break
    except (OSError, ValueError, IndexError):
        return _UNAVAILABLE
    if not total:
        return _UNAVAILABLE
    return round(max(0.0, min(100.0, 100.0 * (1.0 - available / total))), 1)


def _cpu_memory() -> Tuple[float, float]:
    """CPU / 内存使用率：psutil 优先，/proc 回退，皆无则 -1.0。"""
    via_psutil = _cpu_memory_via_psutil()
    if via_psutil is not None:
        return round(via_psutil[0], 1), round(via_psutil[1], 1)
    return _cpu_via_proc(), _memory_via_proc()


# ─── 磁盘 / 端口 / 运行时长 ────────────────────────────────────


def _data_dir() -> Path:
    """数据目录（与 __main__ / engines 同一解析口径）。"""
    from ..common.engines import data_dir

    return data_dir()


def _disk() -> Tuple[float, float]:
    """数据目录所在盘：``(已用占比 %, 剩余 GiB)``；测不到返回 (-1.0, -1.0)。"""
    try:
        usage = shutil.disk_usage(str(_data_dir()))
    except OSError as exc:
        logger.warning("system health: disk_usage failed: %s", exc)
        return _UNAVAILABLE, _UNAVAILABLE
    if not usage.total:
        return _UNAVAILABLE, _UNAVAILABLE
    used_percent = round(100.0 * usage.used / usage.total, 1)
    free_gb = round(usage.free / (1024 ** 3), 2)
    return used_percent, free_gb


def _gateway_port() -> int:
    """实际监听端口：数据目录 ``gateway.port`` > ``$PORT`` > 8080。"""
    try:
        raw = (_data_dir() / "gateway.port").read_text(encoding="utf-8").strip()
        port = int(raw)
        if 1 <= port <= 65535:
            return port
    except (OSError, ValueError):
        pass
    raw_env = (os.environ.get("PORT") or "").strip()
    try:
        port = int(raw_env)
        if 1 <= port <= 65535:
            return port
    except ValueError:
        pass
    return 8080


# ─── 网关状态（复用 /v1/ready 就绪态）──────────────────────────


def _readiness_kwargs(request: Optional[Request]) -> Dict[str, Any]:
    """从 app.state 取就绪采集的接线参数（拿不到时按未接线算）。"""
    kwargs: Dict[str, Any] = {
        "scheduler_host": None,
        "scheduler_boot_thread": None,
        "scheduler_wired": False,
        "scheduler_start_deadline": None,
        "scheduler_start_timeout_s": None,
        "kernel_report": None,
        "kernel_wired": False,
    }
    if request is None:
        return kwargs
    try:
        state = request.app.state
        kwargs.update(
            scheduler_host=getattr(state, "local_scheduler_host", None),
            scheduler_boot_thread=getattr(state, "scheduler_host_thread", None),
            scheduler_wired=True,
            scheduler_start_deadline=getattr(state, "scheduler_start_deadline", None),
            scheduler_start_timeout_s=getattr(state, "scheduler_start_timeout_s", None),
            kernel_report=getattr(state, "kernel_lifecycle_report", None),
            kernel_wired=True,
        )
    except Exception:  # noqa: BLE001 - 拿不到 app.state 时按未接线算
        pass
    return kwargs


async def _readiness_overall(request: Optional[Request]) -> str:
    """就绪总体：``ready`` → ``ok``，其余 → ``degraded``（10 秒缓存）。"""
    now = time.monotonic()
    if now - float(_readiness_cache.get("at") or 0.0) < _READINESS_CACHE_TTL_S:
        return str(_readiness_cache.get("status") or "degraded")
    status = "degraded"
    try:
        # 与 readiness_probe 同一采集入口、同一 2 秒探针池预算。
        payload, _code = await _run_probe(
            lambda: _readiness_payload_sync("system-health", **_readiness_kwargs(request))
        )
        status = "ok" if payload.get("status") == "ready" else "degraded"
    except ProbeTimeout:
        logger.warning("system health: readiness probe timed out; reporting degraded")
        status = "degraded"
    except Exception as exc:  # noqa: BLE001 - 就绪采集失败≠网关已死，如实降级
        logger.warning("system health: readiness check failed: %s", exc)
        status = "degraded"
    _readiness_cache["at"] = now
    _readiness_cache["status"] = status
    return status


# ─── 端点 ──────────────────────────────────────────────────────


@router.get("/health")
async def system_health(request: Request) -> Dict[str, Any]:
    """宿主健康：真实测量的 CPU / 内存 / 磁盘 + 就绪态推导的网关状态。"""
    cpu_percent, memory_percent = await _run_probe(_cpu_memory)
    disk_used_percent, disk_free_gb = _disk()
    from ..dual_engine.computer import default_sidecar_status

    return {
        "cpu_percent": cpu_percent,
        "memory_percent": memory_percent,
        "disk_used_percent": disk_used_percent,
        "disk_free_gb": disk_free_gb,
        "gateway_status": await _readiness_overall(request),
        "gateway_port": _gateway_port(),
        "uptime_seconds": round(time.time() - _PROCESS_START, 1),
        "sidecar": default_sidecar_status(),
    }


@router.post("/sidecar/restart")
async def sidecar_restart() -> Dict[str, Any]:
    """手动重启双引擎 sidecar（急停/失败后的显式恢复路）。

    清急停锁定与重启预算后真 respawn 并做健康握手；失败如实 503
    带原因，绝不报假 ok。spawn+握手在探针线程池跑（15 秒预算），
    不堵事件循环。"""
    from ..dual_engine.computer import (
        SidecarUnavailableError,
        restart_default_sidecar,
    )

    try:
        status = await _run_probe(restart_default_sidecar, timeout=15.0)
    except ProbeTimeout:
        logger.warning("sidecar manual restart timed out")
        raise HTTPException(
            status_code=503,
            detail="双引擎重启超时，请稍候在设置里刷新状态确认。",
        ) from None
    except SidecarUnavailableError as exc:
        logger.warning("sidecar manual restart failed: %s", exc)
        raise HTTPException(
            status_code=503,
            detail=f"双引擎重启失败：{exc}",
        ) from None
    return {"ok": True, "sidecar": status}
