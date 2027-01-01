"""网关内内存看门狗（FULLMARKS 泄漏修复 Phase 1）。

外部看护只能在进程死后替换；本看门狗在进程内提前动作，目标是
"永远不要 SIGBUS 死"（配额超限时 SQLite WAL 回写失败、内核送 SIGBUS
瞬间杀进程，无 traceback——2026-12-01 R1 根因定版）：

* WARN 768MB：只记日志；
* FLUSH >1GB：``gc.collect`` + ``malloc_trim(0)``，记警告；60 秒内
  不重复 flush；
* RESTART >1.2GB：连续两次采样（30 秒间隔）都超阈值才动手——写检查点
  标记文件（pid/RSS/时间/原因）+ 记 CRITICAL，然后向自己发 SIGTERM。
  uvicorn 收到 SIGTERM 走优雅关停（lifespan shutdown 半段会停排程器、
  停审计 checkpointer），看护/主管进程按既有规则拉起新实例；没有主管
  进程时，进程干净退出（退出码 143），也好过 SIGBUS 横死。

重启动作每进程只做一次。瞬时峰值（单次采样超阈值）只 flush 不重启。

可注入 ``rss_fn`` / ``on_flush`` / ``on_restart`` 做单元测试；生产
默认 RSS 走 psutil 唯一权威（common.system_metrics 单出口，跨平台；
全球扩展第二十批分片B 删手写回退——旧面 Windows 无回退模块时
ImportError 逃逸、macOS 峰值单位误乘）。
"""
from __future__ import annotations

import gc
import logging
import os
import signal
import threading
import time
from pathlib import Path
from typing import Callable

from ..logging_config import log_event
from ..common.env_parse import env_flag
from ..common.env_parse import env_float as _env_float
from ..common.env_parse import env_int as _env_mb
from ..common.memory_value import judged_bytes, judged_interval, judged_timestamp
from ..common.thread_stop import StoppableThreadMixin
from ..common.atomic_write import atomic_write_json
from ..common.watch_value import (judged_action, judged_alive,
                                  judged_count, judged_flag_true,
                                  judged_interval_s, judged_marker_path,
                                  judged_threshold, judged_ts_or_none,
                                  judged_watch_dir)

logger = logging.getLogger(__name__)

#: 环境变量开关：默认开；设为 0 关闭（测试/排障用）。
ENABLE_ENV = "JARVIS_MEMORY_WATCHDOG"
FLUSH_MB_ENV = "JARVIS_MEMORY_WATCHDOG_FLUSH_MB"
RESTART_MB_ENV = "JARVIS_MEMORY_WATCHDOG_RESTART_MB"
WARN_MB_ENV = "JARVIS_MEMORY_WATCHDOG_WARN_MB"
INTERVAL_ENV = "JARVIS_MEMORY_WATCHDOG_INTERVAL_S"
MARKER_ENV = "JARVIS_MEMORY_WATCHDOG_MARKER"

DEFAULT_WARN_MB = 768
DEFAULT_FLUSH_MB = 1000
DEFAULT_RESTART_MB = 1200
DEFAULT_INTERVAL_S = 30.0
#: flush 后这么久内不重复 flush。
FLUSH_COOLDOWN_S = 60.0
#: 连续这么多次采样超重启阈值才动手（防瞬时峰值误杀）。
RESTART_CONFIRM_SAMPLES = 2


def read_rss_bytes() -> int:
    """当前进程 RSS（字节）；读不到返回 0（不猜数字）。"""
    try:
        from ..common.system_metrics import process_rss_bytes

        return process_rss_bytes()
    except Exception:  # noqa: BLE001 - 读不到就不触发阈值动作
        return 0


def watchdog_enabled() -> bool:
    """默认开；显式 0/false/no/off 才关（env_parse 唯一权威）。"""
    return env_flag(ENABLE_ENV)


class MemoryWatchdog(StoppableThreadMixin):
    """内存看门狗：后台线程定期采样 RSS，按阈值 flush / restart。"""

    def __init__(
        self,
        *,
        warn_bytes: int | None = None,
        flush_bytes: int | None = None,
        restart_bytes: int | None = None,
        interval_s: float | None = None,
        rss_fn: Callable[[], int] | None = None,
        on_flush: Callable[[int], None] | None = None,
        on_restart: Callable[[int], None] | None = None,
        marker_path: str | Path | None = None,
    ) -> None:
        self.warn_bytes = judged_bytes(warn_bytes, judged_bytes(
            _env_mb(WARN_MB_ENV, DEFAULT_WARN_MB) * 1024 * 1024,
            DEFAULT_WARN_MB * 1024 * 1024))
        self.flush_bytes = judged_bytes(flush_bytes, judged_bytes(
            _env_mb(FLUSH_MB_ENV, DEFAULT_FLUSH_MB) * 1024 * 1024,
            DEFAULT_FLUSH_MB * 1024 * 1024))
        self.restart_bytes = judged_bytes(restart_bytes, judged_bytes(
            _env_mb(RESTART_MB_ENV, DEFAULT_RESTART_MB) * 1024 * 1024,
            DEFAULT_RESTART_MB * 1024 * 1024))
        self.interval_s = judged_interval(interval_s, judged_interval(
            _env_float(INTERVAL_ENV, DEFAULT_INTERVAL_S), DEFAULT_INTERVAL_S))
        self._rss_fn = rss_fn if callable(rss_fn) else read_rss_bytes
        self._on_flush = on_flush if callable(on_flush) else self._default_flush
        self._on_restart = (on_restart if callable(on_restart)
                            else self._default_restart)
        self._marker_path = judged_marker_path(marker_path) or \
            judged_marker_path(os.environ.get(MARKER_ENV) or "")
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None
        self._last_flush_at = 0.0
        self._restart_samples = 0
        self._restarted = False
        #: 最近一次采样（诊断用）。
        self.last_rss_bytes = 0
        self.last_action = "ok"

    # -- 动作 ---------------------------------------------------------- #

    def _default_flush(self, rss: int) -> None:
        """>1GB：回收 Python 对象 + 把堆顶还给 OS（有界缓存已有上限，
        无需再砍；身份 2048 / 记忆 4096 均已封顶）。"""
        try:
            gc.collect()
        except Exception:  # noqa: BLE001 - flush 失败只记日志
            logger.warning("memory watchdog gc failed", exc_info=True)
        try:
            from .export_pool import malloc_trim

            malloc_trim()
        except Exception:  # noqa: BLE001 - trim 失败只记日志
            logger.warning("memory watchdog malloc_trim failed", exc_info=True)

    def _default_restart(self, rss: int) -> None:
        """ >1.2GB（已连续两次采样确认）：写检查点标记 + SIGTERM 自杀，
        让 uvicorn 优雅关停、主管进程拉起新实例。"""
        marker = {
            "reason": "memory_watchdog_restart",
            "pid": os.getpid(),
            "rss_bytes": rss,
            "rss_mb": round(rss / 1024 / 1024, 1),
            "threshold_mb": round(self.restart_bytes / 1024 / 1024, 1),
            "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        }
        # Re-judged at write time (watchdog-check-e): a tampered
        # _marker_path or secret/alias JARVIS_DATA_DIR rode verbatim
        # into the marker path, and write_text followed a marker
        # symlink onto its target. Atomic replace swaps the symlink
        # itself; judged paths only.
        path = judged_marker_path(self._marker_path)
        if not path:
            base = judged_watch_dir(
                os.environ.get("JARVIS_DATA_DIR") or "", Path("data"))
            path = str(base / "memory_watchdog_restart.json")
        try:
            atomic_write_json(path, marker)
        except (OSError, ValueError):
            logger.warning(
                "memory watchdog marker write failed: %s", path, exc_info=True
            )
        logger.critical(
            "MEMORY WATCHDOG RESTART: rss=%.1fMB > %.1fMB, checkpoint "
            "marker=%s, sending SIGTERM for graceful restart",
            rss / 1024 / 1024,
            self.restart_bytes / 1024 / 1024,
            path,
        )
        # FULLMARKS Phase 4：崩溃前兆（重启）是关键事件，必须有结构化事件。
        log_event(
            logger, "memory.restart",
            f"内存看门狗重启：RSS {rss / 1024 / 1024:.1f}MB 超过 "
            f"{self.restart_bytes / 1024 / 1024:.1f}MB，检查点 {path}，"
            "发 SIGTERM 优雅重启",
            level=logging.CRITICAL,
            rss_mb=round(rss / 1024 / 1024, 1),
            threshold_mb=round(self.restart_bytes / 1024 / 1024, 1),
            marker_path=str(path),
        )
        try:
            os.kill(os.getpid(), signal.SIGTERM)
        except OSError:
            logger.warning(
                "memory watchdog SIGTERM failed, exiting", exc_info=True
            )
            os._exit(143)  # noqa: SLOS001 - SIGTERM 发不出时干净退出

    # -- 判定 ---------------------------------------------------------- #

    def check_once(self, *, now: float | None = None) -> str:
        """采样一次并执行对应动作；返回动作名（测试用）。"""
        now = judged_timestamp(now, time.time()) if now is not None \
            else time.time()
        self.warn_bytes = judged_bytes(
            self.warn_bytes, DEFAULT_WARN_MB * 1024 * 1024)
        self.flush_bytes = judged_bytes(
            self.flush_bytes, DEFAULT_FLUSH_MB * 1024 * 1024)
        self.restart_bytes = judged_bytes(
            self.restart_bytes, DEFAULT_RESTART_MB * 1024 * 1024)
        try:
            raw_rss = self._rss_fn()
        except Exception:  # noqa: BLE001 - 读不到就不触发阈值动作
            raw_rss = 0
        rss = judged_bytes(raw_rss, 0)
        self.last_rss_bytes = rss
        if rss <= 0:
            self.last_action = "ok"
            return "ok"
        if rss > self.restart_bytes:
            self._restart_samples = judged_count(self._restart_samples) + 1
            if self._restart_samples >= RESTART_CONFIRM_SAMPLES:
                if not judged_flag_true(self._restarted):
                    self._restarted = True
                    self.last_action = "restart"
                    if callable(self._on_restart):
                        try:
                            self._on_restart(rss)
                        except Exception:  # noqa: BLE001
                            logger.warning(
                                "memory watchdog on_restart failed",
                                exc_info=True)
                    return "restart"
                self.last_action = "restart-pending"
                return "restart-pending"
            self.last_action = "restart-confirming"
            return "restart-confirming"
        self._restart_samples = 0
        if rss > self.flush_bytes:
            last_flush = judged_ts_or_none(self._last_flush_at) or 0.0
            if last_flush > now:
                last_flush = 0.0
            if now - last_flush >= FLUSH_COOLDOWN_S:
                self._last_flush_at = now
                self.last_action = "flush"
                logger.warning(
                    "MEMORY WATCHDOG FLUSH: rss=%.1fMB > %.1fMB, "
                    "gc + malloc_trim",
                    rss / 1024 / 1024,
                    self.flush_bytes / 1024 / 1024,
                )
                # FULLMARKS Phase 4：崩溃前兆（flush）是关键事件。
                log_event(
                    logger, "memory.flush",
                    f"内存看门狗 flush：RSS {rss / 1024 / 1024:.1f}MB 超过 "
                    f"{self.flush_bytes / 1024 / 1024:.1f}MB，gc + malloc_trim",
                    level=logging.WARNING,
                    rss_mb=round(rss / 1024 / 1024, 1),
                    threshold_mb=round(self.flush_bytes / 1024 / 1024, 1),
                )
                if callable(self._on_flush):
                    try:
                        self._on_flush(rss)
                    except Exception:  # noqa: BLE001
                        logger.warning(
                            "memory watchdog on_flush failed",
                            exc_info=True)
                return "flush"
            self.last_action = "flush-cooldown"
            return "flush-cooldown"
        if rss > self.warn_bytes:
            self.last_action = "warn"
            logger.warning(
                "MEMORY WATCHDOG WARN: rss=%.1fMB > %.1fMB",
                rss / 1024 / 1024,
                self.warn_bytes / 1024 / 1024,
            )
            # FULLMARKS Phase 4：崩溃前兆（warn）是关键事件。
            log_event(
                logger, "memory.warn",
                f"内存看门狗警告：RSS {rss / 1024 / 1024:.1f}MB 超过 "
                f"{self.warn_bytes / 1024 / 1024:.1f}MB",
                level=logging.WARNING,
                rss_mb=round(rss / 1024 / 1024, 1),
                threshold_mb=round(self.warn_bytes / 1024 / 1024, 1),
            )
            return "warn"
        self.last_action = "ok"
        return "ok"

    # -- 线程 ---------------------------------------------------------- #

    def start(self) -> bool:
        """起后台采样线程（daemon；失败不抛）。

        返回 True 表示本实例拥有采样线程（已起或 pending 重起）；
        False 表示同类单例已在跑、本实例没起线程——调用方不得把
        本实例登记成 owner，否则 shutdown 停的是空实例，真线程
        成孤儿继续采样（CI 53208301051 shard31 孤儿看门狗在
        pytest RSS>1200MB 后 SIGTERM 整片，exit 241 无 FAILED）。
        """
        if not self._start_probe(
            name="memory-watchdog",
            failure_message="memory watchdog iteration failed",
            log=logger,
        ):
            return False
        self.interval_s = judged_interval_s(self.interval_s, DEFAULT_INTERVAL_S)
        logger.info(
            "Memory watchdog started (warn >%.0fMB, flush >%.0fMB, "
            "restart >%.0fMB, interval %.0fs)",
            judged_threshold(self.warn_bytes, DEFAULT_WARN_MB * 1024 * 1024)
            / 1024 / 1024,
            judged_threshold(self.flush_bytes, DEFAULT_FLUSH_MB * 1024 * 1024)
            / 1024 / 1024,
            judged_threshold(
                self.restart_bytes, DEFAULT_RESTART_MB * 1024 * 1024)
            / 1024 / 1024,
            self.interval_s,
        )
        return True

    def status(self) -> dict:
        """当前状态（诊断用；不含任何敏感信息）。"""
        return {
            "enabled": watchdog_enabled(),
            "warn_mb": round(judged_threshold(
                self.warn_bytes, DEFAULT_WARN_MB * 1024 * 1024)
                / 1024 / 1024, 1),
            "flush_mb": round(judged_threshold(
                self.flush_bytes, DEFAULT_FLUSH_MB * 1024 * 1024)
                / 1024 / 1024, 1),
            "restart_mb": round(judged_threshold(
                self.restart_bytes, DEFAULT_RESTART_MB * 1024 * 1024)
                / 1024 / 1024, 1),
            "interval_s": judged_interval_s(
                self.interval_s, DEFAULT_INTERVAL_S),
            "last_rss_mb": round(
                judged_bytes(self.last_rss_bytes, 0) / 1024 / 1024, 1),
            "last_action": judged_action(self.last_action),
            "restarted": judged_flag_true(self._restarted),
            "alive": judged_alive(self._thread),
        }
