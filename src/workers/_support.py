"""worker / scheduler 共用的小工具：审计强制、信号收敛。"""

from __future__ import annotations

import asyncio
import logging
import os
import signal
from typing import Any, Dict, Optional

from src.kernels.audit import AuditEventType, AuditScope, log_event

logger = logging.getLogger("jarvis.worker")

PRINCIPAL = "jarvis-worker"


def require_audit_env() -> None:
    """Fail closed: no audit store, no worker.

    `AuditStore` deliberately refuses to fall back to a default path (that
    would silently pollute the frozen evidence store). We surface that
    requirement at process start instead of at the first task.
    """
    if not os.environ.get("AUDIT_DB_PATH"):
        raise RuntimeError(
            "AUDIT_DB_PATH is not set. Workers refuse to run without an audit "
            "store; point AUDIT_DB_PATH at the AuditStore sqlite file."
        )


def audit(
    action: str,
    outcome: str,
    details: Dict[str, Any],
    correlation_id: Optional[str] = None,
) -> None:
    # 审计失败 = 进程级失败：绝不吞掉。
    log_event(
        AuditEventType.STATE_CHANGE,
        PRINCIPAL,
        AuditScope.L1,
        outcome,
        details={"action": action, **details},
        correlation_id=correlation_id,
    )


def install_stop_handlers(loop: asyncio.AbstractEventLoop) -> asyncio.Event:
    """SIGINT/SIGTERM/SIGBREAK → asyncio.Event（Windows 兼容）。

    Windows 的 ProactorEventLoop 不支持 `loop.add_signal_handler`，所以用
    `signal.signal` + `call_soon_threadsafe`。
    """
    stop = asyncio.Event()

    def _handle(signum, _frame) -> None:
        logger.info("signal %s received, stopping", signum)
        loop.call_soon_threadsafe(stop.set)

    for name in ("SIGINT", "SIGTERM", "SIGBREAK"):
        sig = getattr(signal, name, None)
        if sig is None:
            continue
        try:
            signal.signal(sig, _handle)
        except (ValueError, OSError):  # 非主线程 / 平台不支持
            logger.debug("cannot install handler for %s", name)
    return stop


async def run_local_scheduler_host(
    *,
    enabled: bool,
    poll_interval: float = 1.0,
) -> int:
    """LocalScheduler 单宿主运行循环（runner/scheduler 共用唯一实现）。

    抢宿主锁 + DB 租约：抢不到/租约忙即让位等待停机信号（不双跑、
    不崩）；本地排程器崩溃不静默，返回 1 让 supervisor 重启。
    enabled=False 时系统周期作业无投递方，明确告警后等待停机。
    """
    import contextlib

    from src.tasks.local_handlers import build_local_scheduler
    from src.tasks.local_scheduler import LocalScheduler

    loop = asyncio.get_running_loop()
    stop = install_stop_handlers(loop)
    local: Optional[LocalScheduler] = None
    local_task: Optional[asyncio.Task] = None
    guard: Optional[object] = None
    if enabled:
        from src.tasks.scheduler_host import (
            claim_local_scheduler_owner, host_lease_busy_reason)

        guard = claim_local_scheduler_owner()
        if guard is not None:
            local = build_local_scheduler(
                audit_sink=lambda action, outcome, details: audit(
                    action, outcome, details))
            if host_lease_busy_reason(local):
                logger.info("local scheduler yields: another host owns "
                            "the lease")
                local.close()
                local = None
                guard.release()
                guard = None
            else:
                local_task = asyncio.create_task(local.run())
    if local_task is None:
        logger.warning(
            "system jobs have no delivery backend in this process: "
            "local scheduler disabled or another host owns it")
    audit("local_scheduler.host_start", "started", {
        "hosting": local_task is not None,
        "local_scheduler_db": local.db_path if local else None,
    })
    error: Optional[BaseException] = None
    try:
        while not stop.is_set():
            if local_task is not None and local_task.done():
                exc = local_task.exception()
                if exc is not None:
                    raise exc
                break
            with contextlib.suppress(TimeoutError):
                await asyncio.wait_for(stop.wait(), timeout=poll_interval)
    except BaseException as exc:  # noqa: BLE001 - 原样上报 supervisor
        error = exc
    finally:
        if local is not None:
            local.stop()
        if local_task is not None:
            try:
                await asyncio.gather(local_task, return_exceptions=True)
            except Exception:  # noqa: BLE001
                logger.exception("local scheduler shutdown failed")
        if local is not None:
            audit("local_scheduler.stop",
                  "attention" if (local.dead_letter_count() or error)
                  else "success",
                  {"stats": local.stats(),
                   "dead_letters": local.dead_letter_count(),
                   "error": str(error) if error else None})
            local.close()
        if guard is not None:
            try:
                guard.release()
            except Exception:  # noqa: BLE001
                logger.exception("local scheduler lock release failed")
    if error is not None:
        logger.error("local scheduler host stopped with error: %s", error)
        return 1
    return 0
