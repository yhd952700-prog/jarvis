"""worker / scheduler 共用的小工具：审计强制、信号收敛。"""

from __future__ import annotations

import asyncio
import logging
import os
import signal
from typing import Any, Dict, Optional

from src.common.worker_value import (
    clean_audit_path, clean_detail_value, clean_details, clean_flag,
    clean_label, clean_poll_interval, error_label)
from src.kernels.audit import AuditEventType, AuditScope, log_event

logger = logging.getLogger("jarvis.worker")

PRINCIPAL = "jarvis-worker"


def require_audit_env() -> None:
    """Fail closed: no audit store, no worker.

    `AuditStore` deliberately refuses to fall back to a default path (that
    would silently pollute the frozen evidence store). We surface that
    requirement at process start instead of at the first task.
    """
    if clean_audit_path(os.environ.get("AUDIT_DB_PATH")) is None:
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
    judged_action = clean_label(action)
    judged_outcome = clean_label(outcome)
    judged_details = clean_details(details)
    judged_correlation = (
        None if correlation_id is None else clean_label(correlation_id))
    if (judged_action is None or judged_outcome is None
            or judged_details is None
            or (correlation_id is not None and judged_correlation is None)):
        raise ValueError("invalid audit action/outcome/details")
    # 审计失败 = 进程级失败：绝不吞掉。details 的 action 已剥，
    # 调用方 action 胜出，绝不被伪造。
    log_event(
        AuditEventType.STATE_CHANGE,
        PRINCIPAL,
        AuditScope.L1,
        judged_outcome,
        details={"action": judged_action, **judged_details},
        correlation_id=judged_correlation,
    )


def install_stop_handlers(loop: asyncio.AbstractEventLoop) -> asyncio.Event:
    """SIGINT/SIGTERM/SIGBREAK → asyncio.Event（Windows 兼容）。

    Windows 的 ProactorEventLoop 不支持 `loop.add_signal_handler`，所以用
    `signal.signal` + `call_soon_threadsafe`。
    """
    try:
        call_soon = getattr(loop, "call_soon_threadsafe", None)
    except Exception:  # noqa: BLE001 - evil loop 属性钩子中性拒绝
        raise ValueError("invalid event loop") from None
    if not callable(call_soon):
        raise ValueError("invalid event loop")
    stop = asyncio.Event()

    def _handle(signum, _frame) -> None:
        logger.info("signal %s received, stopping", signum)
        call_soon(stop.set)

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

    judged_poll = clean_poll_interval(poll_interval)
    if judged_poll is None:
        raise ValueError("invalid poll_interval")
    poll_interval = judged_poll
    enabled = clean_flag(enabled)
    loop = asyncio.get_running_loop()
    stop = install_stop_handlers(loop)
    local: Optional[LocalScheduler] = None
    local_task: Optional[asyncio.Task] = None
    guard: Optional[object] = None
    error: Optional[BaseException] = None

    def _safe(label, fn):
        # 清理步失败只报类型，绝不泄漏 guard/掩盖原错误（worker-check-c）。
        try:
            return fn()
        except Exception as exc:  # noqa: BLE001
            logger.error("%s failed: %s", label, error_label(exc))
            return None

    try:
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
                    _safe("local scheduler close", local.close)
                    local = None
                    _safe("local scheduler lock release", guard.release)
                    guard = None
                else:
                    local_task = asyncio.create_task(local.run())
        if local_task is None:
            logger.warning(
                "system jobs have no delivery backend in this process: "
                "local scheduler disabled or another host owns it")

        def _db_path():
            try:
                return clean_detail_value(local.db_path) if local else None
            except Exception:  # noqa: BLE001 - 属性钩子不掩盖宿主
                return None
        audit("local_scheduler.host_start", "started", {
            "hosting": local_task is not None,
            "local_scheduler_db": _db_path(),
        })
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
            _safe("local scheduler stop", local.stop)
        if local_task is not None:
            try:
                await asyncio.gather(local_task, return_exceptions=True)
            except Exception as exc:  # noqa: BLE001
                logger.error("local scheduler shutdown failed: %s",
                             error_label(exc))
        if local is not None:
            def _stop_audit():
                dead = local.dead_letter_count()
                judged_dead = dead if type(dead) is int and dead > 0 else 0
                audit("local_scheduler.stop",
                      "attention" if (judged_dead or error) else "success",
                      {"stats": clean_detail_value(local.stats()),
                       "dead_letters": clean_detail_value(dead),
                       "error": error_label(error) if error else None})
            _safe("local scheduler stop audit", _stop_audit)
            _safe("local scheduler close", local.close)
        if guard is not None:
            _safe("local scheduler lock release", guard.release)
    if error is not None:
        logger.error("local scheduler host stopped with error: %s",
                     error_label(error))
        return 1
    return 0
