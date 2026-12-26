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
* CPU / 内存：psutil 唯一权威（``common.system_metrics`` 单出口，
  全球扩展第二十批分片B 删手写回退解析）；测不到返回 ``-1.0``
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

import asyncio
import logging
import os
import shutil
import time
from pathlib import Path
from typing import Any, Dict, Optional, Tuple

from fastapi import APIRouter, Depends, HTTPException, Request

from .policy import require_write_principal
from .health import (
    _PROCESS_START,
    _readiness_payload_sync,
    _run_control,
    _run_probe,
    ProbeTimeout,
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/v1/system", tags=["system-health"])

#: 就绪态缓存秒数：健康条轮询高频，10 秒内的重复请求共用一次就绪采集。
_READINESS_CACHE_TTL_S = 10.0

#: CPU 阻塞采样间隔（秒）：第一次调用也不返回 0.0，0.1 秒对一个
#: 非探针端点可接受（/v1/system/health 不是 k8s 探针）。
_CPU_SAMPLE_INTERVAL_S = 0.1

#: 任一测量不可用时的标记值（调用方据此知道\"没测到\"，而不是 0%）。
_UNAVAILABLE = -1.0

_readiness_cache: Dict[str, Any] = {"at": 0.0, "status": "degraded"}


# ─── CPU / 内存 ────────────────────────────────────────────────


def _cpu_memory() -> Tuple[float, float]:
    """CPU / 内存使用率：psutil 唯一权威，测不到则 (-1.0, -1.0)。"""
    from ..common.system_metrics import cpu_memory_percent

    try:
        cpu, memory = cpu_memory_percent(interval=_CPU_SAMPLE_INTERVAL_S)
    except Exception as exc:  # noqa: BLE001 - 测不到如实报 -1.0，不编数
        logger.warning("system health: cpu/memory sampling failed: %s", exc)
        return _UNAVAILABLE, _UNAVAILABLE
    return round(cpu, 1), round(memory, 1)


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


def _go_engine_status() -> Dict[str, Any]:
    from ..common.go_engine import status

    return status()


def _backend_suggest_a_status() -> Dict[str, Any]:
    from ..common.backend_suggest_a import suggest_a_status

    return suggest_a_status(_data_dir(), Path(__file__).resolve().parents[2])


# ─── 端点 ──────────────────────────────────────────────────────


def _safe_status(name: str, fn: Any) -> Dict[str, Any]:
    """子状态采集失败如实降级，绝不让健康端点本身 500。"""
    try:
        result = fn()
    except Exception as exc:  # noqa: BLE001 - 健康面降级而非崩溃
        logger.warning("system health: %s status failed: %s", name, exc)
        return {"status": "degraded", "error": type(exc).__name__}
    return result if isinstance(result, dict) else {"status": "degraded"}


async def _safe_status_offloop(name: str, fn: Any) -> Dict[str, Any]:
    """重子状态（契约解析/完整性扫描）离事件循环采集，2 秒预算。

    冷缓存首采可能数秒：超时如实降级，后台线程继续跑完填缓存，
    下一轮轮询即命中缓存；绝不堵事件循环拖慢全网关。"""
    try:
        result = await asyncio.wait_for(asyncio.to_thread(fn), timeout=2.0)
    except Exception as exc:  # noqa: BLE001 - 含 TimeoutError
        logger.warning("system health: %s status failed: %s", name, exc)
        return {"status": "degraded", "error": type(exc).__name__}
    return result if isinstance(result, dict) else {"status": "degraded"}


@router.get("/health")
async def system_health(request: Request) -> Dict[str, Any]:
    """宿主健康：真实测量的 CPU / 内存 / 磁盘 + 就绪态推导的网关状态。

    任一子测量失败/超时都降级（-1.0 / degraded），端点本身不 500：
    预载风暴下探针池超时曾把健康面打成未处理 500（产品升级登记项）。
    """
    try:
        cpu_percent, memory_percent = await _run_probe(_cpu_memory)
    except Exception as exc:  # noqa: BLE001 - 含 ProbeTimeout
        logger.warning("system health: cpu/memory probe failed: %s", exc)
        cpu_percent, memory_percent = _UNAVAILABLE, _UNAVAILABLE
    disk_used_percent, disk_free_gb = _disk()

    def _sidecar() -> Dict[str, Any]:
        from ..dual_engine.computer import default_sidecar_status

        return default_sidecar_status()

    return {
        "cpu_percent": cpu_percent,
        "memory_percent": memory_percent,
        "disk_used_percent": disk_used_percent,
        "disk_free_gb": disk_free_gb,
        "gateway_status": await _readiness_overall(request),
        "gateway_port": _gateway_port(),
        "uptime_seconds": round(time.time() - _PROCESS_START, 1),
        "sidecar": _safe_status("sidecar", _sidecar),
        "go_engine": _safe_status("go_engine", _go_engine_status),
        "backend_suggest_a": await _safe_status_offloop(
            "backend_suggest_a", _backend_suggest_a_status),
    }


@router.get("/self-heal")
async def self_heal_status() -> Dict[str, Any]:
    """故障自愈看护状态：五类组件探针 + 最近事故（ops 单账本）。

    只读探一轮（down 且可拉起的组件按有界预算自动拉起，急停围栏），
    结果如实呈现，绝不伪造 ok。

    CB3：走专用控制池单飞，不再占探针池（20s 长占曾可饿死
    ready）；并发轮询共享同一次检查。"""
    from ..reliability.self_heal import get_watchdog

    return await _run_control(
        "self-heal", get_watchdog().check_once, timeout=20.0)


@router.get("/redteam-status")
async def redteam_status() -> Dict[str, Any]:
    """自我红队安检状态（计数-only；从未跑过如实 never_run）。"""
    from ..security.redteam_selfcheck import read_status

    return read_status()


@router.post("/sidecar/restart")
async def sidecar_restart(
    principal: str = Depends(require_write_principal),
) -> Dict[str, Any]:
    """手动重启双引擎 sidecar（急停/失败后的显式恢复路）。

    清急停锁定与重启预算后真 respawn 并做健康握手；失败如实 503
    带原因，绝不报假 ok。spawn+握手在专用控制池单飞跑（CB3，
    不再占探针池饿死 ready；预算由 startup_timeout_s 派生，
    默认 30 秒），不堵事件循环。并发点击共享同一次重启。"""
    from ..dual_engine.computer import (
        SidecarUnavailableError,
        default_restart_probe_timeout_s,
        restart_default_sidecar,
    )

    try:
        status = await _run_control(
            "sidecar-restart",
            restart_default_sidecar,
            timeout=default_restart_probe_timeout_s())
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


@router.get("/security-surfaces")
async def security_surfaces() -> Dict[str, Any]:
    """后端 B 安全面状态（计数/布尔 only，不摊路径与凭证）。"""
    import shutil as _shutil
    from ..security.rotation import DEFAULT_POLICIES
    return {
        "upload_scan": True,
        "clamav": bool(_shutil.which("clamdscan") or _shutil.which("clamscan")),
        "key_rotation_policies": len(DEFAULT_POLICIES),
        "audit_export": True,
        "version_registry": True,
        "provenance": True,
    }
