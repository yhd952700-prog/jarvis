"""磁盘压力探针与优雅降级（FULLMARKS Phase 2，磁盘线）。

背景（2026-12-01 R1 根因定版）：本机用户配额是硬约束——文件系统有空余
仍报 ``Errno 122 Disk quota exceeded``；配额耗尽曾致 SQLite WAL 回写失败、
网关被 SIGBUS 瞬间杀死（无 traceback）。基底已把各 store 移出 WAL
（``src/common/sqlite_no_mmap.py``：DELETE + mmap_size=0），所以写盘失败
不再经过 mmap 回写、不会再 SIGBUS 横死；但失败本身仍需优雅处理：

* 关键路径（审计、审批决定）按 Phase 1 审计 fail-closed 口径显性失败
  （503 + 零状态变更）：审计 store 的 ``_write_with_retry`` 对 SQLITE_FULL
  有界重试后抛 ``AuditDiskFullError``；本模块不改写该口径，只提供统一的
  磁盘满错误分类（``is_disk_full_error``），让各调用点识别同一类故障。
* 非关键写盘（每日自动备份、后台快照、导出临时文件）暂停并告警/降级：
  降级态由本模块的探针维护，写盘方在动手前查 ``disk_degraded()``，动手
  中遇到磁盘满错误经 ``note_disk_full_error`` 立即置降级并清理半成品。

探针为什么是写探针而不是 ``shutil.disk_usage``：用户配额在
``disk_usage`` 里不可见——文件系统空余 39G 时配额仍可耗尽。唯一权威的
判定是「真的写一个字节再 fsync」。``JARVIS_DISK_MIN_FREE_MB`` 只是可选
的附加阈值（文件系统层面的余量告警），默认 0 表示只用写探针。

结构对标 ``src/gateway/memory_watchdog.py``：env 可配阈值/间隔、连续
两次采样确认才翻转（防瞬时抖动误报）、可注入 ``probe_fn`` / 回调做单元
测试、探针线程永不杀网关（异常只记日志）。

恢复只走探针：单次侥幸写成功不清降级——配额在限额线上下浮动时，
一次写成功不能证明压力解除；连续两次探针成功才恢复。
"""
from __future__ import annotations

import errno
import logging
import os
import shutil
import sqlite3
import threading
import time
import uuid
from pathlib import Path
from typing import Callable, Optional

from ..logging_config import log_event

logger = logging.getLogger(__name__)

#: 环境变量开关：默认开；设为 0 关闭（测试/排障用）。
ENABLE_ENV = "JARVIS_DISK_PRESSURE_ENABLED"
INTERVAL_ENV = "JARVIS_DISK_PRESSURE_INTERVAL_S"
PROBE_DIR_ENV = "JARVIS_DISK_PROBE_DIR"
MIN_FREE_MB_ENV = "JARVIS_DISK_MIN_FREE_MB"

DEFAULT_INTERVAL_S = 30.0
#: 连续这么多次探针失败才置降级 / 连续这么多次成功才恢复（防抖动）。
CONFIRM_FAILURES = 2
CONFIRM_SUCCESSES = 2
#: 探针写大小：1 个块，够触发配额判定即可。
_PROBE_BYTES = 4096

#: 磁盘满的 OS errno：ENOSPC（28，无空间）与 EDQUOT（122，配额超限）。
_DISK_FULL_ERRNOS = {errno.ENOSPC}
if hasattr(errno, "EDQUOT"):
    _DISK_FULL_ERRNOS.add(errno.EDQUOT)  # type: ignore[attr-defined]

#: SQLite 主结果码：13 FULL / 10 IOERR（配额耗尽时以 IOERR 形态出现）。
_SQLITE_FULL = 13
_SQLITE_IOERR = 10

#: 文本匹配（大小写不敏感）：覆盖 sqlite3 错误串与 OSError strerror。
_DISK_FULL_SUBSTRINGS = (
    "disk full",
    "database or disk is full",
    "no space left",
    "disk quota exceeded",
    "quota exceeded",
    "no space left on device",
)


def is_disk_full_error(exc: BaseException | None) -> bool:
    """判断一次异常是否由磁盘满/配额耗尽引起（分类器，供各写盘方共用）。

    覆盖四类信号，任一命中即判真：
    1. ``OSError.errno`` 为 ENOSPC / EDQUOT；
    2. ``sqlite3`` 错误码 13（FULL），或 10（IOERR）且文本含磁盘满措辞；
    3. 异常类型名为 ``AuditDiskFullError``（审计 store 的 fail-closed 错误，
       按类名识别以避免本模块反向 import ``src.kernels.audit``）；
    4. 异常文本含磁盘满措辞（大小写不敏感）。

    BUSY / LOCKED / READONLY 等其它 sqlite 码一律判假——锁竞争不是磁盘满，
    绝不能因此停掉备份。
    """
    if exc is None:
        return False
    if type(exc).__name__ == "AuditDiskFullError":
        return True
    code = getattr(exc, "sqlite_errorcode", None)
    if isinstance(code, int):
        primary = code & 0xFF
        if primary == _SQLITE_FULL:
            return True
        if primary == _SQLITE_IOERR:
            # IOERR 本身不等同于磁盘满（如权限、设备错）：只认带磁盘满文本的。
            text = str(exc).lower()
            if any(s in text for s in _DISK_FULL_SUBSTRINGS):
                return True
            return False
    err_no = getattr(exc, "errno", None)
    if isinstance(err_no, int) and err_no in _DISK_FULL_ERRNOS:
        return True
    text = str(exc).lower()
    return any(s in text for s in _DISK_FULL_SUBSTRINGS)


def _env_float(name: str, default: float) -> float:
    try:
        return float((os.environ.get(name) or "").strip() or default)
    except ValueError:
        return default


def _env_int(name: str, default: int) -> int:
    try:
        return int((os.environ.get(name) or "").strip() or default)
    except ValueError:
        return default


def pressure_enabled() -> bool:
    """默认开；显式 0/false/no/off 才关。"""
    return (os.environ.get(ENABLE_ENV) or "1").strip().lower() not in (
        "0", "false", "no", "off",
    )


def _default_probe_dir() -> Path:
    data_dir = (os.environ.get("JARVIS_DATA_DIR") or "").strip()
    if data_dir:
        return Path(data_dir)
    probe_dir = (os.environ.get(PROBE_DIR_ENV) or "").strip()
    if probe_dir:
        return Path(probe_dir)
    return Path("data")


def probe_write(probe_dir: str | Path, *, min_free_bytes: int = 0) -> None:
    """一次写探针：写 4KB + fsync + 删；失败即抛原异常（调用方分类）。

    可选的 ``min_free_bytes`` 是文件系统层面的附加阈值：写探针之前先看
    ``shutil.disk_usage``，余量不足即抛 ``OSError(ENOSPC)``——但它看不到
    用户配额，永远只是附加项，写探针才是权威判定。
    """
    probe_dir = Path(probe_dir)
    if min_free_bytes > 0:
        try:
            free = shutil.disk_usage(str(probe_dir)).free
        except OSError:
            # 余量读不到时不臆断：交给写探针裁决。
            free = None
        if free is not None and free < min_free_bytes:
            raise OSError(
                errno.ENOSPC,
                f"disk free space {free} bytes below threshold "
                f"{min_free_bytes} bytes",
            )
    probe_dir.mkdir(parents=True, exist_ok=True)
    probe_path = probe_dir / f".disk-pressure-probe-{os.getpid()}-{uuid.uuid4().hex[:8]}"
    try:
        with open(probe_path, "wb") as handle:
            handle.write(b"\0" * _PROBE_BYTES)
            handle.flush()
            os.fsync(handle.fileno())
    finally:
        try:
            probe_path.unlink(missing_ok=True)
        except OSError:
            pass


class DiskPressureMonitor:
    """磁盘压力监视器：后台线程定期写探针，按确认次数翻转降级态。"""

    def __init__(
        self,
        *,
        probe_dir: str | Path | None = None,
        min_free_bytes: int | None = None,
        interval_s: float | None = None,
        confirm_failures: int = CONFIRM_FAILURES,
        confirm_successes: int = CONFIRM_SUCCESSES,
        probe_fn: Callable[[], None] | None = None,
        on_degraded: Callable[[str], None] | None = None,
        on_recovered: Callable[[], None] | None = None,
    ) -> None:
        self.probe_dir = Path(
            probe_dir
            if probe_dir is not None
            else (os.environ.get(PROBE_DIR_ENV) or _default_probe_dir())
        )
        self.min_free_bytes = (
            min_free_bytes
            if min_free_bytes is not None
            else _env_int(MIN_FREE_MB_ENV, 0) * 1024 * 1024
        )
        self.interval_s = (
            interval_s
            if interval_s is not None
            else _env_float(INTERVAL_ENV, DEFAULT_INTERVAL_S)
        )
        self.confirm_failures = max(1, confirm_failures)
        self.confirm_successes = max(1, confirm_successes)
        self._probe_fn = probe_fn or (
            lambda: probe_write(self.probe_dir, min_free_bytes=self.min_free_bytes)
        )
        self._on_degraded = on_degraded
        self._on_recovered = on_recovered
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None
        self._lock = threading.Lock()
        self._degraded = False
        self._fail_streak = 0
        self._ok_streak = 0
        #: 最近一次探针结果（诊断用）。
        self.last_probe_ok: bool | None = None
        self.last_probe_error: str | None = None
        self.last_probe_ts: float | None = None
        self.last_degraded_ts: float | None = None
        self.last_recovered_ts: float | None = None
        self.degraded_transitions = 0
        self.recovered_transitions = 0

    # -- 状态 ---------------------------------------------------------- #

    @property
    def degraded(self) -> bool:
        """当前是否处于磁盘压力降级态（线程安全读）。"""
        with self._lock:
            return self._degraded

    def note_disk_full_error(self, exc: BaseException) -> bool:
        """真实写盘方遇到磁盘满错误时调：立即置降级，不等探针确认。

        返回 True 表示本次调用确实翻转了状态（首次置降级时记 CRITICAL，
        重复命中只记 warning，避免同一压力下日志刷屏）。
        """
        if not is_disk_full_error(exc):
            return False
        with self._lock:
            if self._degraded:
                return False
            self._degraded = True
            self._fail_streak = self.confirm_failures
            self._ok_streak = 0
            self.last_degraded_ts = time.time()
            self.last_probe_error = str(exc)
            self.degraded_transitions += 1
        logger.critical(
            "DISK PRESSURE DEGRADED (write failure): %s; non-critical writes "
            "paused, critical writes will fail closed (503, no state change)",
            exc,
        )
        # FULLMARKS Phase 4：降级翻转是关键事件，必须有结构化事件。
        log_event(
            logger, "disk.degraded",
            f"磁盘压力降级（写失败）：{exc}；非关键写盘已暂停",
            level=logging.CRITICAL,
            reason="write_failure", error=str(exc),
            degraded_transitions=int(self.degraded_transitions),
        )
        if self._on_degraded is not None:
            try:
                self._on_degraded(str(exc))
            except Exception:  # noqa: BLE001 - 回调失败不影响降级态
                logger.warning("disk pressure on_degraded failed", exc_info=True)
        return True

    # -- 判定 ---------------------------------------------------------- #

    def check_once(self) -> str:
        """探针一次并执行对应翻转；返回动作名（测试用）。

        ok / probe-failed / degraded / degraded-confirming / recovering /
        recovered。
        """
        now = time.time()
        try:
            self._probe_fn()
        except Exception as exc:  # noqa: BLE001 - 探针失败本身就是信号
            self.last_probe_ok = False
            self.last_probe_error = str(exc)
            self.last_probe_ts = now
            with self._lock:
                self._ok_streak = 0
                self._fail_streak += 1
                if self._degraded:
                    return "degraded"
                if self._fail_streak >= self.confirm_failures:
                    self._degraded = True
                    self.last_degraded_ts = now
                    self.degraded_transitions += 1
                    degraded = True
                else:
                    return "degraded-confirming"
            if degraded:
                logger.critical(
                    "DISK PRESSURE DEGRADED (probe failed %d consecutive "
                    "times): %s; non-critical writes paused",
                    self._fail_streak, exc,
                )
                # FULLMARKS Phase 4：降级翻转是关键事件，必须有结构化事件。
                log_event(
                    logger, "disk.degraded",
                    f"磁盘压力降级（探针连续失败 {self._fail_streak} 次）：{exc}；"
                    "非关键写盘已暂停",
                    level=logging.CRITICAL,
                    reason="probe_failed", error=str(exc),
                    fail_streak=int(self._fail_streak),
                    degraded_transitions=int(self.degraded_transitions),
                )
                if self._on_degraded is not None:
                    try:
                        self._on_degraded(str(exc))
                    except Exception:  # noqa: BLE001 - 回调失败不影响降级态
                        logger.warning(
                            "disk pressure on_degraded failed", exc_info=True
                        )
                return "degraded"
            return "degraded-confirming"
        self.last_probe_ok = True
        self.last_probe_error = None
        self.last_probe_ts = now
        with self._lock:
            self._fail_streak = 0
            self._ok_streak += 1
            if not self._degraded:
                return "ok"
            if self._ok_streak >= self.confirm_successes:
                self._degraded = False
                self.last_recovered_ts = now
                self.recovered_transitions += 1
                recovered = True
            else:
                return "recovering"
        if recovered:
            logger.warning(
                "DISK PRESSURE RECOVERED (probe succeeded %d consecutive "
                "times); non-critical writes resumed",
                self._ok_streak,
            )
            # FULLMARKS Phase 4：恢复翻转与降级同等关键，必须有结构化事件。
            log_event(
                logger, "disk.recovered",
                f"磁盘压力恢复（探针连续成功 {self._ok_streak} 次）；"
                "非关键写盘已恢复",
                level=logging.WARNING,
                ok_streak=int(self._ok_streak),
                recovered_transitions=int(self.recovered_transitions),
            )
            if self._on_recovered is not None:
                try:
                    self._on_recovered()
                except Exception:  # noqa: BLE001 - 回调失败不影响恢复态
                    logger.warning(
                        "disk pressure on_recovered failed", exc_info=True
                    )
            return "recovered"
        return "recovering"

    # -- 线程 ---------------------------------------------------------- #

    def start(self) -> None:
        """起后台探针线程（daemon；失败不抛）。"""
        if self._thread is not None and self._thread.is_alive():
            return

        def _loop() -> None:
            while not self._stop.is_set():
                try:
                    self.check_once()
                except Exception:  # noqa: BLE001 - 探针永不杀网关
                    logger.warning(
                        "disk pressure probe iteration failed", exc_info=True
                    )
                self._stop.wait(self.interval_s)

        self._thread = threading.Thread(
            target=_loop, name="disk-pressure-probe", daemon=True
        )
        self._thread.start()
        logger.info(
            "Disk pressure monitor started (probe_dir=%s, min_free_mb=%.1f, "
            "interval %.0fs, confirm %d failures / %d successes)",
            self.probe_dir,
            self.min_free_bytes / 1024 / 1024,
            self.interval_s,
            self.confirm_failures,
            self.confirm_successes,
        )

    def stop(self) -> None:
        """停探针线程（关停半段调用；最多等一个间隔）。"""
        self._stop.set()
        thread = self._thread
        if thread is not None and thread.is_alive():
            thread.join(timeout=self.interval_s + 1)

    def status(self) -> dict:
        """当前状态（诊断/健康接口用；不含任何敏感信息）。"""
        with self._lock:
            degraded = self._degraded
            fail_streak = self._fail_streak
            ok_streak = self._ok_streak
        return {
            "enabled": True,
            "degraded": degraded,
            "status": "degraded" if degraded else "healthy",
            "display_status": (
                "磁盘压力降级：非关键写盘已暂停" if degraded else "磁盘写盘正常"
            ),
            "probe_dir": str(self.probe_dir),
            "min_free_mb": round(self.min_free_bytes / 1024 / 1024, 1),
            "interval_s": self.interval_s,
            "last_probe_ok": self.last_probe_ok,
            "last_probe_error": self.last_probe_error,
            "last_probe_ts": self.last_probe_ts,
            "fail_streak": fail_streak,
            "ok_streak": ok_streak,
            "last_degraded_ts": self.last_degraded_ts,
            "last_recovered_ts": self.last_recovered_ts,
            "degraded_transitions": self.degraded_transitions,
            "recovered_transitions": self.recovered_transitions,
            "alive": self._thread.is_alive() if self._thread else False,
        }


_monitor_lock = threading.Lock()
_monitor: DiskPressureMonitor | None = None


def get_disk_monitor() -> DiskPressureMonitor:
    """进程内单例磁盘压力监视器（懒建；线程安全）。"""
    global _monitor
    with _monitor_lock:
        if _monitor is None:
            _monitor = DiskPressureMonitor()
        return _monitor


def set_disk_monitor(monitor: DiskPressureMonitor) -> None:
    """把一个已启动的监视器登记为进程单例（网关 lifespan 用）。

    P2-7：lifespan 起的监视器须是 ``disk_status()`` / ``/v1/ready`` 读到的
    同一个，否则就绪检查读到的是一个从未探针过的空单例、永远报健康。
    旧单例（如有）先停掉，避免两个探针线程并存。
    """
    global _monitor
    with _monitor_lock:
        old = _monitor
        _monitor = monitor
    if old is not None and old is not monitor:
        old.stop()


def reset_disk_monitor() -> None:
    """测试用：停掉并丢弃单例（下次 get 时重建）。"""
    global _monitor
    with _monitor_lock:
        old = _monitor
        _monitor = None
    if old is not None:
        old.stop()


def disk_degraded() -> bool:
    """当前是否处于磁盘压力降级态（写盘方动手前的快速判定）。"""
    try:
        return get_disk_monitor().degraded
    except Exception:  # noqa: BLE001 - 监视器本身坏了不拦写盘
        return False


def note_disk_full_error(exc: BaseException) -> bool:
    """真实写盘失败快通道：磁盘满错误立即置降级。返回是否翻转了状态。"""
    try:
        return get_disk_monitor().note_disk_full_error(exc)
    except Exception:  # noqa: BLE001 - 标记失败不改变调用方的错误
        return False


def disk_status() -> dict:
    """当前磁盘压力状态（健康接口用；监视器坏了也返回可解释的字典）。"""
    try:
        return get_disk_monitor().status()
    except Exception as exc:  # noqa: BLE001 - 健康面不能因监视器而中断
        return {
            "enabled": False,
            "degraded": False,
            "status": "degraded",
            "display_status": "磁盘压力状态未知",
            "last_probe_error": f"{type(exc).__name__}: {exc}",
        }
