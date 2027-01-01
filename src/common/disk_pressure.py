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

Judgement sole authority (dual-engine 208A): the
``is_disk_full_error`` classification verdict (None
false, AuditDiskFullError type name true, sqlite
primary code FULL true / IOERR only with disk-full
text and otherwise false outright, errno ENOSPC /
EDQUOT true, else disk-full substrings decide) lives
ONLY in the TS core
``sidecar/src/disk-full-judgement.ts`` (IPC
``disk.full``, global_legacy envelope); the former
Python judgement in this module was deleted. This
module is now a thin adapter probing in the old order
staged per phase (None / type name, then
sqlite_errorcode, then text only for IOERR, then
errno, then final text -- legacy short-circuits keep
their exact probe sequence) and extracting typed
facts only (type name, exact stored sqlite code /
errno integers, platform EDQUOT flag,
substring-presence flags); the exception text itself
never crosses IPC. Core unavailable fails closed --
no disk-full verdict is fabricated either way.
"""
from __future__ import annotations
from src.common.policy_value import CONCRETE_PATH_TYPE_NAMES

import errno
import logging
import os
import shutil
import threading
import time
import uuid
from pathlib import Path
from typing import Callable

from ..logging_config import log_event
from .watch_value import (judged_alive, judged_confirm, judged_count,
                          judged_error_text, judged_flag_true,
                          judged_interval_s, judged_min_free,
                          judged_ts_or_none, judged_watch_dir)
from .env_parse import env_flag
from .env_parse import env_float as _env_float
from .env_parse import env_int as _env_int
from .thread_stop import StoppableThreadMixin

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

#: 平台是否定义 EDQUOT（typed fact；errno 判定在 TS 核心）。
_EDQUOT_PRESENT = hasattr(errno, "EDQUOT")

#: 文本子串词汇（大小写不敏感）：覆盖 sqlite3 错误串与 OSError
#: strerror。适配器只提取在位旗，any 判定与优先级在 TS 核心。
_DISK_FULL_SUBSTRINGS = (
    "disk full",
    "database or disk is full",
    "no space left",
    "disk quota exceeded",
    # disk-check-b: bare "quota exceeded" classified API/model
    # quota errors as disk-full and paused backups; the real
    # EDQUOT strerror is "disk quota exceeded" (above).
    "insufficient disk space",
    "no space left on device",
)


def _disk_full_present_flags(text: str) -> list:
    """Substring-presence flags on the folded matching form.

    Fullwidth / NBSP / zero-width spellings of "disk full" are
    the same verdict (disk-check-b); judgement stays in the TS
    core, the adapter only extracts flags from folded text.
    """
    import unicodedata

    folded = unicodedata.normalize("NFKC", text)

    def _form(replacement):
        chars = "".join(
            replacement if unicodedata.category(ch) == "Cf"
            or ch == "\u034f"
            or 0xFE00 <= ord(ch) <= 0xFE0F else ch
            for ch in folded)
        return " ".join(chars.lower().split())

    # Invisible split inside a word ("d\u200bisk") and between
    # words ("disk\u200bfull") are both the same phrase.
    forms = (_form(""), _form(" "))
    return [any(sub in form for form in forms)
            for sub in _DISK_FULL_SUBSTRINGS]


def _disk_full_judge(params, errors):
    from src.dual_engine.disk_full_judgement import judge

    verdict = judge("disk_full_judgement", params)
    if verdict.get("action") == "raise":
        source = str(verdict.get("source"))
        if source in errors:
            raise errors[source]
        raise TypeError(
            f"disk full probe {source} failed "
            "without a captured error")
    return verdict


def _int_fact(value):
    """Typed integer fact from the exact stored value
    (unbound as_integer_ratio; bool reads as 0/1);
    overridden __and__/__eq__/__hash__ on an int
    subclass is not honoured -- registered narrowing,
    the legacy comparisons read the stored value
    absent such overrides."""
    if value is None:
        return {"kind": "none"}
    if isinstance(value, int):
        return {"kind": "int",
                "value": str(int.as_integer_ratio(value)[0])}
    return {"kind": "other"}


def is_disk_full_error(exc: BaseException | None) -> bool:
    """判断一次异常是否由磁盘满/配额耗尽引起（分类器，供各写盘方共用）。

    分类判定在 TS 核心（dual208 A），本函数只按旧序分阶段提取
    探针事实：None / 类型名在先，其后 sqlite_errorcode，IOERR
    才探文本，其后 errno，最后文本兜底——旧短路的探针序不变
    （AuditDiskFullError 类名不触属性、IOERR 无磁盘满文本直接
    判假不落 errno）。异常原文不进 IPC，只送子串在位旗。核心
    不可用抛错 fail-closed，绝不本地编造判定。BUSY / LOCKED
    等锁竞争不是磁盘满，绝不能因此停掉备份。
    """
    errors: dict[str, BaseException] = {}
    params: dict = {"phase": "head", "is_none": exc is None,
                    "type_name": None, "error_source": None}
    if exc is not None:
        try:
            name = type(exc).__name__
            params["type_name"] = name if isinstance(name, str) else None
        except BaseException as probe_exc:  # noqa: BLE001 - TS selects
            errors["type_name_probe"] = probe_exc
            params["error_source"] = "type_name_probe"
    verdict = _disk_full_judge(params, errors)
    while verdict.get("action") == "continue":
        nxt = verdict.get("next")
        if nxt == "code":
            params = {"phase": "code", "code": None,
                      "error_source": None}
            try:
                params["code"] = _int_fact(
                    getattr(exc, "sqlite_errorcode", None))
            except BaseException as probe_exc:  # noqa: BLE001
                errors["code_probe"] = probe_exc
                params["error_source"] = "code_probe"
        elif nxt == "errno":
            params = {"phase": "errno", "errno": None,
                      "edquot_present": _EDQUOT_PRESENT,
                      "error_source": None}
            try:
                params["errno"] = _int_fact(
                    getattr(exc, "errno", None))
            except BaseException as probe_exc:  # noqa: BLE001
                errors["errno_probe"] = probe_exc
                params["error_source"] = "errno_probe"
        elif nxt == "text":
            params = {"phase": "text", "present": None,
                      "error_source": None}
            try:
                text = str.__getitem__(str(exc), slice(None))
                params["present"] = _disk_full_present_flags(text)
            except BaseException as probe_exc:  # noqa: BLE001
                errors["text_probe"] = probe_exc
                params["error_source"] = "text_probe"
        else:  # pragma: no cover - core contract guard
            raise TypeError(f"disk full core bad next: {nxt!r}")
        verdict = _disk_full_judge(params, errors)
    return bool(verdict.get("value"))


def pressure_enabled() -> bool:
    """默认开；显式 0/false/no/off 才关（env_parse 唯一权威）。"""
    return env_flag(ENABLE_ENV)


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
    if type(probe_dir) is not str and not (
            type(probe_dir).__name__ in CONCRETE_PATH_TYPE_NAMES
            and type(probe_dir).__module__ == "pathlib") \
            or not str(probe_dir).strip():
        raise ValueError("invalid probe dir")
    judged = judged_watch_dir(probe_dir, Path("data"))
    if judged == Path("data") and str(probe_dir).strip() not in (
            "data", "./data"):
        raise ValueError("invalid probe dir")
    probe_dir = judged
    min_free_bytes = judged_min_free(min_free_bytes)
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


class DiskPressureMonitor(StoppableThreadMixin):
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
        self.probe_dir = judged_watch_dir(
            probe_dir if probe_dir is not None
            else (os.environ.get(PROBE_DIR_ENV) or _default_probe_dir()),
            _default_probe_dir())
        self.min_free_bytes = judged_min_free(
            min_free_bytes if min_free_bytes is not None
            else _env_int(MIN_FREE_MB_ENV, 0) * 1024 * 1024)
        self.interval_s = judged_interval_s(
            interval_s if interval_s is not None
            else _env_float(INTERVAL_ENV, DEFAULT_INTERVAL_S),
            DEFAULT_INTERVAL_S)
        self.confirm_failures = judged_confirm(
            confirm_failures, CONFIRM_FAILURES)
        self.confirm_successes = judged_confirm(
            confirm_successes, CONFIRM_SUCCESSES)
        self._probe_fn = probe_fn if callable(probe_fn) else (
            lambda: probe_write(
                judged_watch_dir(self.probe_dir, _default_probe_dir()),
                min_free_bytes=judged_min_free(self.min_free_bytes)))
        self._on_degraded = on_degraded if callable(on_degraded) else None
        self._on_recovered = on_recovered if callable(on_recovered) else None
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
            return judged_flag_true(self._degraded)

    def note_disk_full_error(self, exc: BaseException) -> bool:
        """真实写盘方遇到磁盘满错误时调：立即置降级，不等探针确认。

        返回 True 表示本次调用确实翻转了状态（首次置降级时记 CRITICAL，
        重复命中只记 warning，避免同一压力下日志刷屏）。
        """
        if not is_disk_full_error(exc):
            return False
        with self._lock:
            if judged_flag_true(self._degraded):
                return False
            self._degraded = True
            self.confirm_failures = judged_confirm(
                self.confirm_failures, CONFIRM_FAILURES)
            self._fail_streak = self.confirm_failures
            self._ok_streak = 0
            self.last_degraded_ts = time.time()
            self.last_probe_error = judged_error_text(str(exc))
            self.degraded_transitions = judged_count(
                self.degraded_transitions) + 1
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
        if not callable(self._probe_fn):
            # Tampered probe_fn read "ok" forever (disk-check-b:
            # degraded state with a fabricated ok action, and a
            # healthy state that never probes again). Rebuild
            # the real default probe, same as construction.
            self._probe_fn = lambda: probe_write(
                judged_watch_dir(self.probe_dir, _default_probe_dir()),
                min_free_bytes=judged_min_free(self.min_free_bytes))
        try:
            self._probe_fn()
        except Exception as exc:  # noqa: BLE001 - 探针失败本身就是信号
            self.last_probe_ok = False
            self.last_probe_error = judged_error_text(str(exc))
            self.last_probe_ts = now
            with self._lock:
                self._ok_streak = 0
                self._fail_streak = judged_count(self._fail_streak) + 1
                self.confirm_failures = judged_confirm(
                    self.confirm_failures, CONFIRM_FAILURES)
                if judged_flag_true(self._degraded):
                    return "degraded"
                if self._fail_streak >= self.confirm_failures:
                    self._degraded = True
                    self.last_degraded_ts = now
                    self.degraded_transitions = judged_count(
                        self.degraded_transitions) + 1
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
            self._ok_streak = judged_count(self._ok_streak) + 1
            self.confirm_successes = judged_confirm(
                self.confirm_successes, CONFIRM_SUCCESSES)
            if not judged_flag_true(self._degraded):
                return "ok"
            if self._ok_streak >= self.confirm_successes:
                self._degraded = False
                self.last_recovered_ts = now
                self.recovered_transitions = judged_count(
                    self.recovered_transitions) + 1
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

    def start(self) -> bool:
        """起后台探针线程（daemon；失败不抛）。

        返回 True 表示本实例拥有探针线程（已起或 pending 重起）；
        False 表示同类单例已在跑、本实例没起线程——调用方不得把
        本实例登记成 owner，否则 shutdown 停空实例、真线程成孤儿
        （与 memory_watchdog 同口径，CI 53208301051 shard31）。
        """
        if not self._start_probe(
            name="disk-pressure-probe",
            failure_message="disk pressure probe iteration failed",
            log=logger,
        ):
            return False
        self.interval_s = judged_interval_s(self.interval_s, DEFAULT_INTERVAL_S)
        self.min_free_bytes = judged_min_free(self.min_free_bytes)
        logger.info(
            "Disk pressure monitor started (probe_dir=%s, min_free_mb=%.1f, "
            "interval %.0fs, confirm %d failures / %d successes)",
            judged_watch_dir(self.probe_dir, _default_probe_dir()),
            self.min_free_bytes / 1024 / 1024,
            self.interval_s,
            judged_confirm(self.confirm_failures, CONFIRM_FAILURES),
            judged_confirm(self.confirm_successes, CONFIRM_SUCCESSES),
        )
        return True

    def status(self) -> dict:
        """当前状态（诊断/健康接口用；不含任何敏感信息）。"""
        with self._lock:
            degraded = judged_flag_true(self._degraded)
            fail_streak = judged_count(self._fail_streak)
            ok_streak = judged_count(self._ok_streak)
        return {
            "enabled": True,
            "degraded": degraded,
            "status": "degraded" if degraded else "healthy",
            "display_status": (
                "磁盘压力降级：非关键写盘已暂停" if degraded else "磁盘写盘正常"
            ),
            "probe_dir": str(judged_watch_dir(
                self.probe_dir, _default_probe_dir())),
            "min_free_mb": round(
                judged_min_free(self.min_free_bytes) / 1024 / 1024, 1),
            "interval_s": judged_interval_s(
                self.interval_s, DEFAULT_INTERVAL_S),
            "last_probe_ok": (self.last_probe_ok
                              if isinstance(self.last_probe_ok, bool)
                              else None),
            "last_probe_error": judged_error_text(self.last_probe_error),
            "last_probe_ts": judged_ts_or_none(self.last_probe_ts),
            "fail_streak": fail_streak,
            "ok_streak": ok_streak,
            "last_degraded_ts": judged_ts_or_none(self.last_degraded_ts),
            "last_recovered_ts": judged_ts_or_none(self.last_recovered_ts),
            "degraded_transitions": judged_count(self.degraded_transitions),
            "recovered_transitions": judged_count(self.recovered_transitions),
            "alive": judged_alive(self._thread),
        }


_monitor_lock = threading.Lock()
_monitor: DiskPressureMonitor | None = None


def get_disk_monitor() -> DiskPressureMonitor:
    """进程内单例磁盘压力监视器（懒建；线程安全）。"""
    global _monitor
    with _monitor_lock:
        if type(_monitor) is not DiskPressureMonitor:
            _monitor = DiskPressureMonitor()
        return _monitor


def set_disk_monitor(monitor: DiskPressureMonitor) -> None:
    """把一个已启动的监视器登记为进程单例（网关 lifespan 用）。

    P2-7：lifespan 起的监视器须是 ``disk_status()`` / ``/v1/ready`` 读到的
    同一个，否则就绪检查读到的是一个从未探针过的空单例、永远报健康。
    旧单例（如有）先停掉，避免两个探针线程并存。
    """
    # Exact type only: a subclass overriding ``degraded`` to
    # always-False became the singleton authority and hid real
    # disk pressure (disk-check-b).
    if type(monitor) is not DiskPressureMonitor:
        return
    global _monitor
    with _monitor_lock:
        old = _monitor
        _monitor = monitor
    if isinstance(old, DiskPressureMonitor) and old is not monitor:
        old.stop()


def reset_disk_monitor() -> None:
    """测试用：停掉并丢弃单例（下次 get 时重建）。"""
    global _monitor
    with _monitor_lock:
        old = _monitor
        _monitor = None
    if isinstance(old, DiskPressureMonitor):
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
            "last_probe_error": judged_error_text(
                f"{type(exc).__name__}: {exc}"),
        }
