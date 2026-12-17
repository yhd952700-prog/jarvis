"""approval claim 后台对账 sweeper（vault-claim-sweeper）。

懒对账只在有流量（claim/consume/preflight）时回收过期 claimed；
进程崩溃后若无人再触发，批准会一直停在已消费态看似丢失。
本 sweeper 在后台定期跑同一口径 reconcile：

- 只回收租约过期的 claimed（崩溃残留），批准恢复未消费可复用；
- finalized/completed/released 绝不动——finalize 后 at-most-once，
  执行窗过期只失去在途标记，批准绝不恢复（只计数观测）；
- 限批循环（单批 limit、单轮最多 max_rounds 批），不长事务扫全表；
- 异常只记异常类型、下一轮重试，绝不阻断执行路径、绝不带明文
  进日志（claim 表本身无明文，审计只记单号/claim/kind）；
- 启动即扫一轮（崩溃重启后不等一个周期、无流量也回收）。

env：JARVIS_CLAIM_SWEEPER=off/0/false/disabled 关闭；
JARVIS_CLAIM_SWEEP_INTERVAL_SECONDS 周期（默认 30，下限 1）。
"""

from __future__ import annotations

import logging
import os
import threading
from typing import Any, Dict, Optional

logger = logging.getLogger(__name__)

ENV_ENABLED = "JARVIS_CLAIM_SWEEPER"
ENV_INTERVAL = "JARVIS_CLAIM_SWEEP_INTERVAL_SECONDS"
_DEFAULT_INTERVAL = 30.0
_BATCH_LIMIT = 200
_MAX_ROUNDS = 50


def sweeper_enabled() -> bool:
    raw = os.environ.get(ENV_ENABLED, "").strip().lower()
    return raw not in ("off", "0", "false", "disabled", "disable", "no")


def sweep_interval_seconds() -> float:
    raw = os.environ.get(ENV_INTERVAL, "").strip()
    try:
        value = float(raw) if raw else _DEFAULT_INTERVAL
    except ValueError:
        return _DEFAULT_INTERVAL
    return max(1.0, value)


class ClaimSweeper:
    """单服务实例的 claim 对账后台线程（幂等 start/stop）。"""

    def __init__(self, service: Any,
                 interval_seconds: Optional[float] = None,
                 batch_limit: int = _BATCH_LIMIT,
                 max_rounds: int = _MAX_ROUNDS) -> None:
        self._service = service
        self._interval = (sweep_interval_seconds()
                          if interval_seconds is None
                          else max(0.05, float(interval_seconds)))
        self._batch_limit = max(1, int(batch_limit))
        self._max_rounds = max(1, int(max_rounds))
        self._stop = threading.Event()
        self._thread: Optional[threading.Thread] = None
        self._lock = threading.Lock()
        self.last_result: Dict[str, Any] = {}
        self.sweep_count = 0

    def sweep_once(self) -> Dict[str, Any]:
        """扫一轮：限批回收过期 claimed 直到不满批或达轮上限。

        返回 {released, finalized_expired, batches}；finalized_expired
        仅观测计数，绝不回收。异常向上抛由调用方记类型（run 循环
        内吞掉继续下一轮；手动调用可感知失败）。
        """
        released = 0
        batches = 0
        for _ in range(self._max_rounds):
            rows = self._service.reconcile_expired_claims(
                limit=self._batch_limit)
            batches += 1
            released += len(rows)
            if len(rows) < self._batch_limit:
                break
        result = {
            "released": released,
            "finalized_expired":
                self._service.store.count_expired_finalized(),
            "batches": batches,
        }
        self.last_result = result
        self.sweep_count += 1
        if released:
            logger.info(
                "approval claim sweep released=%d finalized_expired=%d",
                released, result["finalized_expired"])
        return result

    def _run(self) -> None:
        while not self._stop.is_set():
            try:
                self.sweep_once()
            except Exception as exc:  # noqa: BLE001 - 下一轮重试
                logger.warning(
                    "approval claim sweep failed: %s",
                    type(exc).__name__)
            self._stop.wait(self._interval)

    def start(self) -> bool:
        """启动后台线程（已启动或 env 关闭时返回 False）。"""
        if not sweeper_enabled():
            return False
        with self._lock:
            if self._thread is not None and self._thread.is_alive():
                return False
            self._stop.clear()
            self._thread = threading.Thread(
                target=self._run, name="jarvis-claim-sweeper",
                daemon=True)
            self._thread.start()
            return True

    def stop(self, timeout: float = 5.0) -> None:
        with self._lock:
            thread = self._thread
            self._thread = None
        self._stop.set()
        if thread is not None and thread is not threading.current_thread():
            thread.join(timeout=timeout)

    @property
    def running(self) -> bool:
        return self._thread is not None and self._thread.is_alive()


_sweeper: Optional[ClaimSweeper] = None
_sweeper_lock = threading.Lock()


def start_claim_sweeper(service: Any) -> Optional[ClaimSweeper]:
    """进程级单例装配：同一进程只起一个 sweeper 线程。

    多个 service 实例指向同一 DB 时首个胜出即可——回收口径是
    DB 级状态机，重复 sweeper 只会空扫。env 关闭返回 None。
    """
    global _sweeper
    if not sweeper_enabled():
        return None
    with _sweeper_lock:
        if _sweeper is not None and _sweeper.running:
            return _sweeper
        _sweeper = ClaimSweeper(service)
        _sweeper.start()
        return _sweeper


def stop_claim_sweeper() -> None:
    global _sweeper
    with _sweeper_lock:
        sweeper, _sweeper = _sweeper, None
    if sweeper is not None:
        sweeper.stop()
