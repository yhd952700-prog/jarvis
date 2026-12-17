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
默认读 ``/proc/self/status`` 的 VmRSS（Linux）。
"""
from __future__ import annotations

import gc
import json
import logging
import os
import signal
import threading
import time
from pathlib import Path
from typing import Callable

from ..logging_config import log_event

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
        with open("/proc/self/status", encoding="utf-8") as handle:
            for line in handle:
                if line.startswith("VmRSS:"):
                    parts = line.split()
                    return int(parts[1]) * 1024
    except (OSError, ValueError, IndexError):
        pass
    try:
        import resource

        # 非 Linux 回落：ru_maxrss 是峰值不是现值，仅作近似。
        return int(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss) * 1024
    except (ValueError, OSError):
        return 0


def _env_mb(name: str, default: int) -> int:
    try:
        return int((os.environ.get(name) or "").strip() or default)
    except ValueError:
        return default


def _env_float(name: str, default: float) -> float:
    try:
        return float((os.environ.get(name) or "").strip() or default)
    except ValueError:
        return default


def watchdog_enabled() -> bool:
    """默认开；显式 0/false/no/off 才关。"""
    return (os.environ.get(ENABLE_ENV) or "1").strip().lower() not in (
        "0", "false", "no", "off",
    )


class MemoryWatchdog:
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
        self.warn_bytes = (
            warn_bytes if warn_bytes is not None
            else _env_mb(WARN_MB_ENV, DEFAULT_WARN_MB) * 1024 * 1024
        )
        self.flush_bytes = (
            flush_bytes if flush_bytes is not None
            else _env_mb(FLUSH_MB_ENV, DEFAULT_FLUSH_MB) * 1024 * 1024
        )
        self.restart_bytes = (
            restart_bytes if restart_bytes is not None
            else _env_mb(RESTART_MB_ENV, DEFAULT_RESTART_MB) * 1024 * 1024
        )
        self.interval_s = (
            interval_s if interval_s is not None
            else _env_float(INTERVAL_ENV, DEFAULT_INTERVAL_S)
        )
        self._rss_fn = rss_fn or read_rss_bytes
        self._on_flush = on_flush or self._default_flush
        self._on_restart = on_restart or self._default_restart
        self._marker_path = marker_path or os.environ.get(MARKER_ENV) or ""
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
        path = self._marker_path
        if not path:
            data_dir = (os.environ.get("JARVIS_DATA_DIR") or "").strip()
            base = Path(data_dir) if data_dir else Path("data")
            path = str(base / "memory_watchdog_restart.json")
        try:
            parent = Path(path).parent
            parent.mkdir(parents=True, exist_ok=True)
            Path(path).write_text(
                json.dumps(marker, ensure_ascii=False, indent=2),
                encoding="utf-8",
            )
        except OSError:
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
        now = time.time() if now is None else now
        rss = self._rss_fn()
        self.last_rss_bytes = rss
        if rss <= 0:
            self.last_action = "ok"
            return "ok"
        if rss > self.restart_bytes:
            self._restart_samples += 1
            if self._restart_samples >= RESTART_CONFIRM_SAMPLES:
                if not self._restarted:
                    self._restarted = True
                    self.last_action = "restart"
                    self._on_restart(rss)
                    return "restart"
                self.last_action = "restart-pending"
                return "restart-pending"
            self.last_action = "restart-confirming"
            return "restart-confirming"
        self._restart_samples = 0
        if rss > self.flush_bytes:
            if now - self._last_flush_at >= FLUSH_COOLDOWN_S:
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
                self._on_flush(rss)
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

    def start(self) -> None:
        """起后台采样线程（daemon；失败不抛）。"""
        if self._thread is not None and self._thread.is_alive():
            return

        def _loop() -> None:
            while not self._stop.is_set():
                try:
                    self.check_once()
                except Exception:  # noqa: BLE001 - 看门狗永不杀网关
                    logger.warning(
                        "memory watchdog iteration failed", exc_info=True
                    )
                self._stop.wait(self.interval_s)

        self._thread = threading.Thread(
            target=_loop, name="memory-watchdog", daemon=True
        )
        self._thread.start()
        logger.info(
            "Memory watchdog started (warn >%.0fMB, flush >%.0fMB, "
            "restart >%.0fMB, interval %.0fs)",
            self.warn_bytes / 1024 / 1024,
            self.flush_bytes / 1024 / 1024,
            self.restart_bytes / 1024 / 1024,
            self.interval_s,
        )

    def stop(self) -> None:
        """停采样线程（关停半段调用；最多等一个间隔）。"""
        self._stop.set()
        thread = self._thread
        if thread is not None and thread.is_alive():
            thread.join(timeout=self.interval_s + 1)

    def status(self) -> dict:
        """当前状态（诊断用；不含任何敏感信息）。"""
        return {
            "enabled": True,
            "warn_mb": round(self.warn_bytes / 1024 / 1024, 1),
            "flush_mb": round(self.flush_bytes / 1024 / 1024, 1),
            "restart_mb": round(self.restart_bytes / 1024 / 1024, 1),
            "interval_s": self.interval_s,
            "last_rss_mb": round(self.last_rss_bytes / 1024 / 1024, 1),
            "last_action": self.last_action,
            "restarted": self._restarted,
            "alive": self._thread.is_alive() if self._thread else False,
        }
