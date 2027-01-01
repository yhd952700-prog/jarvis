"""approval claim 后台对账 sweeper（vault-claim-sweeper）。

懒对账只在有流量（claim/consume/preflight）时回收过期 claimed；
进程崩溃后若无人再触发，批准会一直停在已消费态看似丢失。
本 sweeper 在后台定期跑同一口径 reconcile：

- 只回收租约过期的 claimed（崩溃残留），批准恢复未消费可复用；
- finalized/completed/released 绝不回收——finalize 后 at-most-once，
  执行窗过期只失去在途标记，批准绝不恢复；终态行只按保留
  策略清理（见下），保留期内证据完整；
- 限批循环（单批 limit、单轮最多 max_rounds 批），不长事务扫全表；
- 异常只记异常类型、下一轮重试，绝不阻断执行路径、绝不带明文
  进日志（claim 表本身无明文，审计只记单号/claim/kind）；
- 启动即扫一轮（崩溃重启后不等一个周期、无流量也回收）。

env：JARVIS_CLAIM_SWEEPER=off/0/false/disabled 关闭；
JARVIS_CLAIM_SWEEP_INTERVAL_SECONDS 周期（默认 30，下限 1）。

保留清理（claim-retention）：同一轮扫尾做终态行保留清理——
只删已终态且过保留期（默认 30 天）的行，终态行总量上限默认
10000（超限删最旧终态行）；claimed（待批/在途占位）与
finalized 执行窗内（在途）永不删，删行不复活批准，清理记
审计 approval_claim_retention_purged（只记 id/计数）。
env：JARVIS_CLAIM_RETENTION=off 只关保留清理（对账照跑）；
JARVIS_CLAIM_RETENTION_DAYS（下限 1 天，防误设 0 删新证据）；
JARVIS_CLAIM_RETENTION_MAX_ROWS（下限 100）。

审计表保留清理（n-retention）：同一轮在 claim 清理之后做
audit_events 保留清理——审计是证据，默认保留 180 天、上限
100000 只观测报 over_cap、绝不删未过期行；清理记审计
audit_retention_purged（脱敏，只记 id/kind/计数/参数）。
env：JARVIS_AUDIT_RETENTION=off 只关审计清理；
JARVIS_AUDIT_RETENTION_DAYS（下限 30 天，防误设小值毁证据）；
JARVIS_AUDIT_RETENTION_MAX_ROWS（下限 1000）。
kernels/audit 哈希链审计不在本策略内（永不删）。
"""

from __future__ import annotations

import logging
import math
import os
import threading
import time
from typing import Any, Dict, Optional

logger = logging.getLogger(__name__)

ENV_ENABLED = "JARVIS_CLAIM_SWEEPER"
ENV_INTERVAL = "JARVIS_CLAIM_SWEEP_INTERVAL_SECONDS"
ENV_RETENTION = "JARVIS_CLAIM_RETENTION"
ENV_RETENTION_DAYS = "JARVIS_CLAIM_RETENTION_DAYS"
ENV_RETENTION_MAX_ROWS = "JARVIS_CLAIM_RETENTION_MAX_ROWS"
ENV_AUDIT_RETENTION = "JARVIS_AUDIT_RETENTION"
ENV_AUDIT_RETENTION_DAYS = "JARVIS_AUDIT_RETENTION_DAYS"
ENV_AUDIT_RETENTION_MAX_ROWS = "JARVIS_AUDIT_RETENTION_MAX_ROWS"
_DEFAULT_INTERVAL = 30.0
_BATCH_LIMIT = 200
_MAX_ROUNDS = 50


def sweeper_enabled() -> bool:
    from src.common.env_parse import env_flag
    return env_flag(ENV_ENABLED)


def retention_enabled() -> bool:
    from src.common.env_parse import env_flag
    return env_flag(ENV_RETENTION)


def retention_days() -> float:
    from .store import DEFAULT_CLAIM_RETENTION_DAYS
    raw = os.environ.get(ENV_RETENTION_DAYS, "").strip()
    try:
        value = float(raw) if raw else DEFAULT_CLAIM_RETENTION_DAYS
    except ValueError:
        return DEFAULT_CLAIM_RETENTION_DAYS
    if not math.isfinite(value):
        return DEFAULT_CLAIM_RETENTION_DAYS
    return min(36500.0, max(1.0, value))


def retention_max_rows() -> int:
    from .store import DEFAULT_CLAIM_RETENTION_MAX_ROWS
    raw = os.environ.get(ENV_RETENTION_MAX_ROWS, "").strip()
    try:
        value = int(raw) if raw else DEFAULT_CLAIM_RETENTION_MAX_ROWS
    except ValueError:
        return DEFAULT_CLAIM_RETENTION_MAX_ROWS
    return min(10_000_000, max(100, value))


def audit_retention_enabled() -> bool:
    from src.common.env_parse import env_flag
    return env_flag(ENV_AUDIT_RETENTION)


def audit_retention_days() -> float:
    from .store import DEFAULT_AUDIT_RETENTION_DAYS
    raw = os.environ.get(ENV_AUDIT_RETENTION_DAYS, "").strip()
    try:
        value = float(raw) if raw else DEFAULT_AUDIT_RETENTION_DAYS
    except ValueError:
        return DEFAULT_AUDIT_RETENTION_DAYS
    if not math.isfinite(value):
        return DEFAULT_AUDIT_RETENTION_DAYS
    # 下限 30 天：审计是证据，误设 0/1 不许毁掉近期追溯窗。
    return min(36500.0, max(30.0, value))


def audit_retention_max_rows() -> int:
    from .store import DEFAULT_AUDIT_RETENTION_MAX_ROWS
    raw = os.environ.get(ENV_AUDIT_RETENTION_MAX_ROWS, "").strip()
    try:
        value = int(raw) if raw else DEFAULT_AUDIT_RETENTION_MAX_ROWS
    except ValueError:
        return DEFAULT_AUDIT_RETENTION_MAX_ROWS
    return min(10_000_000, max(1000, value))


def sweep_interval_seconds() -> float:
    raw = os.environ.get(ENV_INTERVAL, "").strip()
    try:
        value = float(raw) if raw else _DEFAULT_INTERVAL
    except ValueError:
        return _DEFAULT_INTERVAL
    if not math.isfinite(value):
        return _DEFAULT_INTERVAL
    return min(36500.0, max(1.0, value))


class ClaimSweeper:
    """单服务实例的 claim 对账后台线程（幂等 start/stop）。"""

    def __init__(self, service: Any,
                 interval_seconds: Optional[float] = None,
                 batch_limit: int = _BATCH_LIMIT,
                 max_rounds: int = _MAX_ROUNDS) -> None:
        self._service = service
        from src.common.duration_value import clamped_duration
        self._interval = (sweep_interval_seconds()
                          if interval_seconds is None
                          else clamped_duration(
                              interval_seconds, default=_DEFAULT_INTERVAL,
                              low=0.05, high=86400.0))
        # Strict ints only: a container crashed construction, bool/
        # float silently became 1/truncated, and an astronomic
        # max_rounds looped the destructive purge without bound.
        self._batch_limit = (max(1, min(10000, batch_limit))
                             if type(batch_limit) is int
                             else _BATCH_LIMIT)
        self._max_rounds = (max(1, min(1000, max_rounds))
                            if type(max_rounds) is int
                            else _MAX_ROUNDS)
        self._stop = threading.Event()
        self._thread: Optional[threading.Thread] = None
        self._stopping = False
        self._restart_pending = False
        self._on_exit: Any = None
        self._lock = threading.Lock()
        self.last_result: Dict[str, Any] = {}
        self.sweep_count = 0
        self._last_logged_audit_over_cap = 0

    @staticmethod
    def _rows(value: Any) -> list:
        # A bare string previously counted as len(chars) purged rows.
        if not isinstance(value, (list, tuple)):
            raise TypeError("sweep rows must be a list")
        return list(value)

    def sweep_once(self) -> Dict[str, Any]:
        """扫一轮：限批回收过期 claimed 直到不满批或达轮上限。

        返回 {released, finalized_expired, batches}；finalized_expired
        仅观测计数，绝不回收。异常向上抛由调用方记类型（run 循环
        内吞掉继续下一轮；手动调用可感知失败）。

        可观测（o-observ）：有实际回收/清理才打一行 INFO（只记
        计数/耗时/批次，绝不记 claim/request id 或明文）；零动作
        一轮不打——周期默认 30s，零轮打行约 2880 行/天纯刷屏。
        audit_over_cap>0 无可删时只在数值变化时打一行观测。
        """
        started = time.monotonic()
        released = 0
        batches = 0
        for _ in range(self._max_rounds):
            rows = self._rows(self._service.reconcile_expired_claims(
                limit=self._batch_limit))
            batches += 1
            released += len(rows)
            if len(rows) < self._batch_limit:
                break
        purged = 0
        purge_error: Optional[str] = None
        if retention_enabled():
            try:
                for _ in range(self._max_rounds):
                    rows = self._rows(
                        self._service.purge_terminal_claims(
                            retention_days=retention_days(),
                            max_rows=retention_max_rows(),
                            limit=self._batch_limit))
                    purged += len(rows)
                    if len(rows) < self._batch_limit:
                        break
            except Exception as exc:  # noqa: BLE001 - 不拖垮对账
                purge_error = type(exc).__name__
                logger.warning(
                    "approval claim retention purge failed: %s",
                    purge_error)
        # 审计表保留清理：claim 清理之后跑（本轮新记的 claim
        # 清理审计 ts 为现在，绝不会同轮被删）；失败只记类型，
        # 与对账/claim 清理互不拖垮。
        audit_purged = 0
        audit_over_cap = 0
        audit_purge_error: Optional[str] = None
        if audit_retention_enabled():
            try:
                for _ in range(self._max_rounds):
                    outcome = self._service.purge_audit_events(
                        retention_days=audit_retention_days(),
                        max_rows=audit_retention_max_rows(),
                        limit=self._batch_limit)
                    if not isinstance(outcome, dict):
                        raise TypeError("audit purge outcome must be dict")
                    purged_rows = self._rows(outcome.get("purged"))
                    from src.common.retention_value import count_or_none
                    over_cap = count_or_none(outcome.get("over_cap"))
                    if over_cap is None:
                        raise TypeError("audit over_cap must be a count")
                    audit_purged += len(purged_rows)
                    audit_over_cap = over_cap
                    if len(purged_rows) < self._batch_limit:
                        break
            except Exception as exc:  # noqa: BLE001 - 不拖垮对账
                audit_purge_error = type(exc).__name__
                logger.warning(
                    "audit retention purge failed: %s",
                    audit_purge_error)
        from src.common.retention_value import count_or_none
        finalized = count_or_none(
            self._service.store.count_expired_finalized())
        result = {
            "released": released,
            "finalized_expired": finalized if finalized is not None else 0,
            "batches": batches,
            "purged": purged,
            "audit_purged": audit_purged,
            "audit_over_cap": audit_over_cap,
        }
        if purge_error:
            result["purge_error"] = purge_error
        if audit_purge_error:
            result["audit_purge_error"] = audit_purge_error
        self.last_result = result
        self.sweep_count += 1
        duration_ms = int((time.monotonic() - started) * 1000)
        result["duration_ms"] = duration_ms
        if released or purged or audit_purged:
            logger.info(
                "approval claim sweep released=%d purged=%d "
                "audit_purged=%d audit_over_cap=%d "
                "finalized_expired=%d batches=%d duration_ms=%d",
                released, purged, audit_purged, audit_over_cap,
                result["finalized_expired"], batches, duration_ms)
            self._last_logged_audit_over_cap = audit_over_cap
        elif audit_over_cap != self._last_logged_audit_over_cap:
            # over_cap 只观测不删未过期行；数值变化才打一行，
            # 持续超限不每轮刷屏，回到 0 也留一行收尾。
            logger.info(
                "approval claim sweep audit_over_cap=%d "
                "audit_purged=0 duration_ms=%d "
                "(observation only, unexpired rows kept)",
                audit_over_cap, duration_ms)
            self._last_logged_audit_over_cap = audit_over_cap
        return result

    def _run(self, stop: threading.Event) -> None:
        try:
            while not stop.is_set():
                try:
                    self.sweep_once()
                except Exception as exc:  # noqa: BLE001 - 下一轮重试
                    logger.warning(
                        "approval claim sweep failed: %s",
                        type(exc).__name__)
                stop.wait(self._interval)
        finally:
            callback = None
            with self._lock:
                if self._thread is threading.current_thread():
                    self._thread = None
                    self._stopping = False
                    pending = self._restart_pending
                    self._restart_pending = False
                    if pending and sweeper_enabled():
                        self._spawn_locked()
                    else:
                        callback = self._on_exit
            if callback is not None:
                try:
                    callback(self)
                except Exception:  # noqa: BLE001 - 回调不拖垮线程退出
                    logger.warning(
                        "approval claim sweeper exit callback failed")

    def _spawn_locked(self) -> bool:
        stop = threading.Event()
        thread = threading.Thread(
            target=self._run, args=(stop,),
            name="jarvis-claim-sweeper", daemon=True)
        self._stop = stop
        self._thread = thread
        self._stopping = False
        try:
            thread.start()
        except Exception as exc:  # noqa: BLE001 - 启动失败可重试
            self._thread = None
            logger.warning(
                "approval claim sweeper start failed: %s",
                type(exc).__name__)
            return False
        logger.info(
            "approval claim sweeper started interval_s=%.1f",
            self._interval)
        return True

    def start(self) -> bool:
        """启动后台线程（已启动或 env 关闭时返回 False）。

        停中重起不双扫：旧线程扫一轮挂住超过 stop join 时，
        句柄保留标记 stopping，重起只挂起 pending，旧线程真
        退出后才起新代（I/J v70 探针：旧实现峰值 2 路并发扫
        同一 DB 的回收/保留清理）。
        """
        if not sweeper_enabled():
            return False
        with self._lock:
            if self._thread is not None and self._thread.is_alive():
                if self._stopping:
                    self._restart_pending = True
                return False
            return self._spawn_locked()

    def stop(self, timeout: float = 5.0) -> None:
        with self._lock:
            self._restart_pending = False
            thread = self._thread
            if thread is not None and thread.is_alive():
                self._stopping = True
            stop = self._stop
        stop.set()
        if thread is not None and thread is not threading.current_thread():
            thread.join(timeout=timeout)
        with self._lock:
            if self._thread is thread and (
                    thread is None or not thread.is_alive()):
                self._thread = None
                self._stopping = False

    @property
    def running(self) -> bool:
        return (self._thread is not None
                and self._thread.is_alive() and not self._stopping)

    @property
    def thread_alive(self) -> bool:
        return self._thread is not None and self._thread.is_alive()


_sweeper: Optional[ClaimSweeper] = None
_sweeper_db_path: Optional[str] = None
_pending_service: Any = None
_pending_db_path: str | None = None
_sweeper_lock = threading.Lock()


def _service_db_path(service: Any) -> Optional[str]:
    return getattr(getattr(service, "store", None), "db_path", None)


def _spawn_global_locked(service: Any,
                         path: str | None) -> ClaimSweeper | None:
    global _sweeper, _sweeper_db_path
    sweeper = ClaimSweeper(service)
    sweeper._on_exit = _sweeper_exited
    _sweeper, _sweeper_db_path = sweeper, path
    if not sweeper.start():
        _sweeper, _sweeper_db_path = None, None
        return None
    return sweeper


def _sweeper_exited(sweeper: ClaimSweeper) -> None:
    global _sweeper, _sweeper_db_path, _pending_service, _pending_db_path
    with _sweeper_lock:
        if _sweeper is not sweeper:
            return
        _sweeper, _sweeper_db_path = None, None
        service, path = _pending_service, _pending_db_path
        _pending_service, _pending_db_path = None, None
        if service is not None and sweeper_enabled():
            _spawn_global_locked(service, path)


def start_claim_sweeper(service: Any) -> Optional[ClaimSweeper]:
    """进程级单例装配：同一进程同一 DB 只起一个 sweeper 线程。

    全部真实入口（gateway api get_service / runtime_gate
    get_gate_service / gateway lifespan 启动）都调本函数装配：
    多个 service 实例指向同一 DB 时首个胜出即可——回收口径是
    DB 级状态机，重复 sweeper 只会空扫。DB 路径变化（env 切
    数据目录）时停旧绑新，绝不让 sweeper 钉死旧库。旧线程
    挂住未真退出时新装配只挂起 pending，绝不双扫（v70）。
    env 关闭返回 None。
    """
    global _pending_service, _pending_db_path
    if not sweeper_enabled():
        return None
    path = _service_db_path(service)
    with _sweeper_lock:
        if _sweeper is not None and _sweeper.thread_alive:
            if path is None or _sweeper_db_path in (None, path):
                _pending_service, _pending_db_path = None, None
                _sweeper.start()
                return _sweeper
            old = _sweeper
            _pending_service, _pending_db_path = service, path
            old.stop()
            if old.thread_alive:
                return None
            # old 真退出但回调可能尚未抢到锁：本处直接接管，
            # 回调随后见 _sweeper 已换人即无-op。
            _pending_service, _pending_db_path = None, None
            return _spawn_global_locked(service, path)
        return _spawn_global_locked(service, path)


def stop_claim_sweeper() -> None:
    global _pending_service, _pending_db_path
    with _sweeper_lock:
        sweeper = _sweeper
        _pending_service, _pending_db_path = None, None
    if sweeper is not None:
        sweeper.stop()
        if not sweeper.thread_alive:
            _sweeper_exited(sweeper)
