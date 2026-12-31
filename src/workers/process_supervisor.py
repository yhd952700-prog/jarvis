"""进程监管：崩溃自动重启 + 指数退避 + 上限死信。

背景：`config/supervisor.conf` 的 supervisord 只给「立即重启、无退避」
（`autorestart=unexpected` + `startretries=3`，三次启动失败即 FATAL），
且重启次数/原因除了一行 `supervisorctl status` 快照外无处可查。本模块是
supervisord 之下的**内层重启引擎**，补齐三件事：

1. 崩溃自动重启：子进程被 kill / 非零退出即重启；干净退出（0）与监管
   主动停机不重启。
2. 指数退避 + 上限：连续失败 `n` 次后的等待为
   `min(base * multiplier ** (n - 1), max_delay)`（默认 2s / ×2 / 300s，
   与 `src/tasks/local_scheduler.py` 的作业退避口径一致）；子进程一次
   运行达到 `stable_seconds`（默认 60s）即认为恢复稳定，连续计数清零。
   连续失败达到 `max_consecutive_failures`（默认 5）即停手：写死信记录
   （状态文件 + 审计事件 `supervisor.dead_letter` + 死信钩子），监管进
   程以退出码 0 退出——supervisord 的 `autorestart=unexpected` 会把 0
   视为干净退出而不再拉起，进程保持停死等人处理（`supervisorctl start`
   可人工恢复）。
3. 重启原因与次数可查：每次变迁都把状态原子写进
   `<state-dir>/<name>.json`（默认
   `$JARVIS_WORKSPACE_ROOT/run/supervisor/<name>.json`），含 state /
   pid / restart_count / consecutive_failures / last_exit_reason /
   next_restart_at / history；`python -m src.workers.process_supervisor
   status --name <name>` 可读。状态文件也是跨监管进程重启的依据：监管
   进程自身被 supervisord 重拉后，会从状态文件恢复连续计数（上轮已死信
   则直接不再拉起，不会因计数清零而无限热循环）。

   4. 死亡报告：子进程每次终止（崩溃 / 信号杀死 / 拉起失败 / 监管主动停机）
   都由监管侧（父进程）在 ``<death-report-dir>/<name>-<pid>-<时间戳>.json``
   留一份结构化死亡报告（schema v1，见 ``src/observability/death_report.py``）：
   最后心跳与内容、崩溃前 RSS（峰值与最后采样）、系统负载、最后 50 行日志、
   启动参数与 uptime、死亡信号 / 退出码，以及“死因定位 / 未定位”结论。
   崩溃进程本身不写盘——报告由监管写，进程已死时仍能产出；报告写失败只
   记日志，绝不拖垮监管循环。状态文件另记 ``last_death_report`` 路径，
   供看护 / 巡检脚本机器读取。

分层：supervisord 只管最外层拉起与 FATAL 兜底；本模块管子进程的重启、
退避、死信与可查状态。`jarvis-app`（uvicorn，自身管理 4 个 worker）
不在此列，仍由 supervisord 直接管理。

用法（见 `config/supervisor.conf` 的 worker / scheduler 段）：

    python -m src.workers.process_supervisor supervise --name jarvis-worker \\
        -- /opt/jarvis/.venv/bin/python -m src.workers.runner
    python -m src.workers.process_supervisor status --name jarvis-worker

环境变量（命令行旗标优先于环境变量，环境变量优先于默认值）：

    JARVIS_SUPERVISOR_BACKOFF_BASE_SECONDS        默认 2.0
    JARVIS_SUPERVISOR_BACKOFF_MULTIPLIER          默认 2.0
    JARVIS_SUPERVISOR_BACKOFF_MAX_SECONDS         默认 300.0
    JARVIS_SUPERVISOR_MAX_CONSECUTIVE_FAILURES    默认 5
    JARVIS_SUPERVISOR_STABLE_SECONDS              默认 60.0
    JARVIS_SUPERVISOR_STOP_TIMEOUT_SECONDS         默认 30.0
    JARVIS_SUPERVISOR_STATE_DIR                   默认见 default_state_dir()
    JARVIS_SUPERVISOR_KIND                        默认 worker
    JARVIS_SUPERVISOR_DEATH_REPORT_DIR            默认见 death_report 模块
    JARVIS_SUPERVISOR_LOG_FILE                    默认无（无日志尾）
    JARVIS_SUPERVISOR_RSS_LIMIT_KB                默认无（无上限对照）
"""

from __future__ import annotations
from src.common.atomic_write import read_bounded_text
from src.common.cli_value import argv_or_raise

import argparse
import contextlib
import importlib.util
import json
import logging
import math
import os
import signal
import subprocess
import sys
import tempfile
import threading
import time
from collections.abc import Callable, Sequence
from pathlib import Path
from types import ModuleType
from typing import Any
from src._time import utc_now_iso_z as _now_iso
from src.common import supervisor_value as _sv
from src.common.dead_letter import (
    DeadLetterHook,
    DeadLetterHooksMixin,
    fire_dead_letter_hooks,
)

logger = logging.getLogger("jarvis.supervisor")

DEFAULT_BACKOFF_BASE_SECONDS = 2.0
DEFAULT_BACKOFF_MULTIPLIER = 2.0
DEFAULT_BACKOFF_MAX_SECONDS = 300.0
DEFAULT_MAX_CONSECUTIVE_FAILURES = 5
DEFAULT_STABLE_SECONDS = 60.0
DEFAULT_STOP_TIMEOUT_SECONDS = 30.0
MAX_HISTORY_ENTRIES = 20

STATE_RUNNING = "running"
STATE_BACKOFF = "backoff"
STATE_DEAD = "dead"
STATE_STOPPED = "stopped"

AuditSink = Callable[[str, str, dict[str, Any]], None]


def _load_death_report() -> ModuleType | None:
    """按文件加载 death_report 模块（不经过 src.observability 包导入）。

    本模块是纯 stdlib 的监管引擎；death_report 同样纯 stdlib，但包级
    ``src/observability/__init__.py`` 会拉起 models/store 等重依赖。用文件
    路径直接加载，既不断链、也不给监管加依赖。加载失败返回 None（调用方
    只记日志、不写报告，监管循环不受影响）。
    """
    path = Path(__file__).resolve().parents[1] / "observability" / "death_report.py"
    try:
        spec = importlib.util.spec_from_file_location("jarvis_death_report", path)
        if spec is None or spec.loader is None:
            return None
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module
    except Exception:  # noqa: BLE001 - 报告模块不可用时退化为无报告
        logger.exception("supervisor: death_report module unavailable, continuing without it")
        return None


_DEATH_REPORT = _load_death_report()

# 死亡报告默认采样间隔：_wait_child 每 0.05s poll 一次，RSS 采样 1s 一次足够
# （VmHWM 本身就是进程启动以来的峰值，采样稀疏不丢峰值）。
DEFAULT_RSS_SAMPLE_INTERVAL_SECONDS = 1.0


def next_delay_seconds(
    failures: int,
    *,
    base: float = DEFAULT_BACKOFF_BASE_SECONDS,
    multiplier: float = DEFAULT_BACKOFF_MULTIPLIER,
    max_delay: float = DEFAULT_BACKOFF_MAX_SECONDS,
) -> float:
    """第 `failures` 次连续失败后的退避秒数（`failures >= 1`）。

    指数退避 + 上限：`min(base * multiplier ** (failures - 1), max_delay)`。
    纯函数，单测精确覆盖。
    """
    if _sv.clean_count(failures, maximum=10**9) is None:
        raise ValueError("failures must be >= 1")
    # 纯函数口径不变：有限巨值由 max_delay 封顶（retry sweep），
    # 配置入口的上限在 ProcessSupervisor 构造判定。
    base = _sv.clean_seconds(base, maximum=None)
    if base is None:
        raise ValueError("backoff delays must be >= 0")
    max_delay = _sv.clean_seconds(max_delay, maximum=None)
    if max_delay is None:
        raise ValueError("backoff delays must be >= 0")
    multiplier = _sv.clean_multiplier(multiplier, capped=False)
    if multiplier is None:
        raise ValueError("backoff_multiplier must be >= 1")
    # Overflow-safe cap (retry sweep 2026-12-26): the power itself
    # overflowed before min() could bound it.
    if base <= 0 or max_delay <= 0:
        return 0.0
    if base >= max_delay or multiplier <= 1:
        return min(float(base), float(max_delay))
    if failures - 1 >= math.ceil(
            (math.log(max_delay) - math.log(base))
            / math.log(multiplier)):
        return float(max_delay)
    return min(base * (multiplier ** (failures - 1)), max_delay)


def default_state_dir() -> Path:
    """状态文件目录：显式 env > workspace > 系统临时目录。"""
    explicit = _sv.clean_path(os.environ.get("JARVIS_SUPERVISOR_STATE_DIR"))
    if explicit is not None:
        return explicit
    workspace = _sv.clean_path(os.environ.get("JARVIS_WORKSPACE_ROOT"))
    if workspace is not None:
        return workspace / "run" / "supervisor"
    return Path(tempfile.gettempdir()) / "jarvis-supervisor"


def _describe_exit(returncode: int | None) -> str:
    """把 Popen returncode 翻成人话：0 / 非零码 / 信号杀死 / 拉起失败。"""
    if returncode is None:
        return "spawn failed"
    if returncode == 0:
        return "clean exit (code 0)"
    if returncode < 0:
        try:
            name = signal.Signals(-returncode).name
        except ValueError:
            name = f"signal {-returncode}"
        return f"killed by {name} (signal {-returncode})"
    return f"exit code {returncode}"


def read_status(state_dir: Path | str, name: str) -> dict[str, Any] | None:
    """读某被监管程序的状态文件；不存在返回 None（不是异常）。

    name/state_dir 先判定（穿越/容器读 None，不读 state_dir 外）；
    存量非 dict 行读 None，不拖垮恢复。
    """
    clean_dir = _sv.clean_path(state_dir)
    clean_name = _sv.clean_name(name)
    if clean_dir is None or clean_name is None:
        return None
    path = clean_dir / f"{clean_name}.json"
    try:
        if path.is_symlink():
            logger.error("supervisor state file is a symlink: %s", path)
            return None
        if path.stat().st_size > 1024 * 1024:
            logger.error("supervisor state file too large: %s", path)
            return None
        parsed = _sv.parse_state_text(read_bounded_text(path, 1024 * 1024))
    except FileNotFoundError:
        return None
    except (OSError, ValueError):
        logger.exception("cannot read supervisor state file %s", path)
        return None
    return parsed


class ProcessSupervisor(DeadLetterHooksMixin):
    """监管一个子进程：崩溃重启、指数退避、上限死信、状态可查。"""

    def __init__(
        self,
        command: Sequence[str],
        *,
        name: str,
        state_dir: Path | str | None = None,
        backoff_base: float = DEFAULT_BACKOFF_BASE_SECONDS,
        backoff_multiplier: float = DEFAULT_BACKOFF_MULTIPLIER,
        backoff_max: float = DEFAULT_BACKOFF_MAX_SECONDS,
        max_consecutive_failures: int = DEFAULT_MAX_CONSECUTIVE_FAILURES,
        stable_seconds: float = DEFAULT_STABLE_SECONDS,
        stop_timeout_seconds: float = DEFAULT_STOP_TIMEOUT_SECONDS,
        stdout: Any = None,
        stderr: Any = None,
        audit_sink: AuditSink | None = None,
        process_kind: str = "worker",
        death_report_dir: Path | str | None = None,
        log_file: Path | str | None = None,
        rss_limit_kb: int | None = None,
        rss_sample_interval_seconds: float = DEFAULT_RSS_SAMPLE_INTERVAL_SECONDS,
    ) -> None:
        clean_name = _sv.clean_name(name)
        if clean_name is None:
            raise ValueError("name must not be empty")
        clean_command = _sv.clean_command(command)
        if clean_command is None:
            raise ValueError("command must not be empty")
        backoff_base = _sv.clean_seconds(backoff_base)
        backoff_max = _sv.clean_seconds(backoff_max)
        if backoff_base is None or backoff_max is None:
            raise ValueError("backoff delays must be >= 0")
        backoff_multiplier = _sv.clean_multiplier(backoff_multiplier)
        if backoff_multiplier is None:
            raise ValueError("backoff_multiplier must be >= 1")
        max_consecutive_failures = _sv.clean_count(max_consecutive_failures)
        if max_consecutive_failures is None:
            raise ValueError("max_consecutive_failures must be >= 1")
        stable_seconds = _sv.clean_seconds(stable_seconds)
        if stable_seconds is None:
            raise ValueError("stable_seconds must be >= 0")
        stop_timeout_seconds = _sv.clean_seconds(
            stop_timeout_seconds, exclusive_minimum=True, maximum=3600.0)
        if stop_timeout_seconds is None:
            raise ValueError("stop_timeout_seconds must be > 0")
        if _DEATH_REPORT is not None:
            process_kind = _sv.clean_kind(
                process_kind, _DEATH_REPORT.PROCESS_KINDS)
            if process_kind is None:
                raise ValueError(
                    f"process_kind must be one of {_DEATH_REPORT.PROCESS_KINDS}")
        elif _sv.clean_text_or_none(process_kind) is None:
            raise ValueError("process_kind must be text")
        rss_sample_interval_seconds = _sv.clean_seconds(
            rss_sample_interval_seconds, exclusive_minimum=True, maximum=60.0)
        if rss_sample_interval_seconds is None:
            raise ValueError("rss_sample_interval_seconds must be > 0")
        if rss_limit_kb is not None and _sv.clean_rss_limit_kb(rss_limit_kb) is None:
            raise ValueError("rss_limit_kb must be a positive int")
        clean_state_dir = (
            _sv.clean_path(state_dir) if state_dir is not None
            else default_state_dir())
        if clean_state_dir is None:
            raise ValueError("state_dir must be a path")
        clean_death_dir = (
            _sv.clean_path(death_report_dir)
            if death_report_dir is not None else None)
        if death_report_dir is not None and clean_death_dir is None:
            raise ValueError("death_report_dir must be a path")
        clean_log_file = (
            _sv.clean_path(log_file) if log_file is not None else None)
        if log_file is not None and clean_log_file is None:
            raise ValueError("log_file must be a path")
        if audit_sink is not None and not callable(audit_sink):
            raise ValueError("audit_sink must be callable")
        command = clean_command
        name = clean_name
        self.command = command
        self.name = name
        self.process_kind = process_kind
        self.death_report_dir = clean_death_dir
        self.log_file = clean_log_file
        self.rss_limit_kb = rss_limit_kb
        self.rss_sample_interval_seconds = rss_sample_interval_seconds
        self.state_dir = clean_state_dir
        self.backoff_base = backoff_base
        self.backoff_multiplier = backoff_multiplier
        self.backoff_max = backoff_max
        self.max_consecutive_failures = max_consecutive_failures
        self.stable_seconds = stable_seconds
        self.stop_timeout_seconds = stop_timeout_seconds
        self._stdout = stdout
        self._stderr = stderr
        self._audit_sink = audit_sink
        self._dead_letter_hooks: list[DeadLetterHook] = []
        self._stop_event = threading.Event()
        self._state_lock = threading.Lock()
        self._child: subprocess.Popen | None = None
        self.restart_count = 0
        # 本轮运行的死亡报告采样（每轮拉起前清零，见 _run_loop）。
        self._run_started_at: str | None = None
        self._run_rss_peak_kb: int | None = None
        self._run_rss_last_kb: int | None = None
        self._run_rss_sampled_at: str | None = None
        self._run_heartbeat_at: str | None = None
        self._run_heartbeat_content: str | None = None
        self._run_signal_sent: str | None = None
        self._last_sample_mono = 0.0
        self.state_dir.mkdir(parents=True, exist_ok=True)
        self._state: dict[str, Any] = {
            "name": name,
            "command": _sv.judged_command(command),
            "state": STATE_STOPPED,
            "pid": None,
            "restart_count": 0,
            "consecutive_failures": 0,
            "last_exit_code": None,
            "last_exit_reason": None,
            "last_started_at": None,
            "last_ended_at": None,
            "last_run_seconds": None,
            "last_death_report": None,
            "next_restart_at": None,
            "next_delay_seconds": None,
            "dead_lettered_at": None,
            "history": [],
        }

    # -- 对外接口 ---------------------------------------------------------
    @property
    def child_pid(self) -> int | None:
        child = self._child
        return child.pid if child is not None else None

    def status(self) -> dict[str, Any]:
        """当前状态快照（与状态文件同构）。"""
        with self._state_lock:
            judged = _sv.judged_state(dict(self._state))
            return judged if judged is not None else {}

    def stop(self) -> None:
        """请求停机：只置事件，不直接杀进程——真正的 TERM/KILL 由主循环
        在 `_wait_child` 里按 `stop_timeout_seconds`  escalate，信号处理
        函数里也只调这一层（异步信号安全）。"""
        self._stop_event.set()

    def run(self) -> int:
        """阻塞监管循环。返回 0 = 正常终态（干净退出 / 主动停机 / 上限死
        信）；返回 1 = 监管自身异常（状态写盘失败等，不应静默）。

        信号处理函数只在循环期间生效，退出时恢复调用方原有的处理函数，
        免得库内嵌使用时永久劫持宿主进程的信号。
        """
        previous = self._install_signal_handlers()
        try:
            return self._run_loop()
        finally:
            self._restore_signal_handlers(previous)

    def _run_loop(self) -> int:
        """`run()` 的循环体（信号处理已由 `run()` 装好）。"""
        consecutive = self._resume_consecutive()
        if consecutive is None:
            # 上一轮已死信：不再拉起，等人工处理。
            logger.warning(
                "supervisor %s: previous run already dead-lettered; "
                "not respawning until an operator restarts it",
                self.name,
            )
            self._audit(
                "supervisor.start",
                "dead_letter",
                {"resumed_dead_letter": True, "restart_count": self.restart_count},
            )
            return 0
        logger.info(
            "supervisor %s: supervising %s (backoff base=%.2fs x%.2f max=%.2fs, "
            "cap=%d consecutive failures, stable=%.1fs)",
            self.name,
            " ".join(_sv.judged_command(self.command)),
            self.backoff_base,
            self.backoff_multiplier,
            self.backoff_max,
            self.max_consecutive_failures,
            self.stable_seconds,
        )
        self._audit(
            "supervisor.start",
            "started",
            {
                "command": _sv.judged_command(self.command),
                "backoff_base": self.backoff_base,
                "backoff_multiplier": self.backoff_multiplier,
                "backoff_max": self.backoff_max,
                "max_consecutive_failures": self.max_consecutive_failures,
                "resumed_consecutive_failures": consecutive,
            },
        )
        while True:
            proc, spawn_error = self._try_spawn()
            started_mono = time.monotonic()
            self._run_started_at = _now_iso()
            self._run_rss_peak_kb = None
            self._run_rss_last_kb = None
            self._run_rss_sampled_at = None
            self._run_heartbeat_at = None
            self._run_heartbeat_content = None
            self._run_signal_sent = None
            self._last_sample_mono = 0.0
            if proc is not None:
                self._child = proc
                self._set_state(
                    STATE_RUNNING,
                    pid=proc.pid,
                    last_started_at=_now_iso(),
                    last_ended_at=None,
                    next_restart_at=None,
                    next_delay_seconds=None,
                    event="started",
                )
                returncode = self._wait_child(proc)
                self._child = None
                run_seconds = time.monotonic() - started_mono
                reason = _describe_exit(returncode)
            else:
                returncode = None
                run_seconds = 0.0
                reason = f"spawn failed: {spawn_error}"
            # 死亡报告由监管侧写（崩溃进程本身不写盘）：每次终止都留一份，
            # 含心跳 / RSS / 系统快照 / 日志尾 / 信号 / 死因定位结论。
            death_report_path = self._write_death_report(
                proc=proc,
                returncode=returncode,
                run_seconds=run_seconds,
                reason=reason,
                spawn_error=spawn_error,
            )
            self._set_state(
                None,
                last_ended_at=_now_iso(),
                last_run_seconds=round(run_seconds, 3),
                last_exit_code=returncode,
                last_exit_reason=reason,
                last_death_report=death_report_path,
            )
            if self._stop_event.is_set():
                self._set_state(STATE_STOPPED, pid=None, event="stopped")
                self._audit("supervisor.stop", "success", {"reason": reason})
                return 0
            if proc is not None and returncode == 0:
                # 干净退出不重启；清零连续计数，免得下次监管启动沿用旧账。
                self._set_state(
                    STATE_STOPPED,
                    pid=None,
                    consecutive_failures=0,
                    event="clean_exit",
                )
                self._audit("supervisor.stop", "success", {"reason": reason})
                return 0
            # 非预期退出：跑满稳定时长算恢复，连续计数清零；否则进位。
            if run_seconds >= self.stable_seconds:
                consecutive = 0
            consecutive += 1
            self._record_history(
                "crashed",
                exit_code=returncode,
                reason=reason,
                run_seconds=round(run_seconds, 3),
            )
            self._set_state(None, consecutive_failures=consecutive)
            if consecutive >= self.max_consecutive_failures:
                self._dead_letter(reason)
                return 0
            delay = next_delay_seconds(
                consecutive,
                base=self.backoff_base,
                multiplier=self.backoff_multiplier,
                max_delay=self.backoff_max,
            )
            logger.warning(
                "supervisor %s: child %s (consecutive failure %d/%d); restarting in %.2fs",
                self.name,
                reason,
                consecutive,
                self.max_consecutive_failures,
                delay,
            )
            self._set_state(
                STATE_BACKOFF,
                pid=None,
                next_delay_seconds=delay,
                next_restart_at=_now_iso(),
                event="backoff",
                delay_seconds=delay,
            )
            self._audit(
                "supervisor.restart",
                "backoff",
                {
                    "reason": reason,
                    "consecutive_failures": consecutive,
                    "delay_seconds": delay,
                    "restart_count": self.restart_count,
                },
            )
            if self._stop_event.wait(delay):
                self._set_state(STATE_STOPPED, event="stopped")
                self._audit("supervisor.stop", "success", {"reason": "stopped during backoff"})
                return 0
            self.restart_count += 1
            self._record_history("restarted", restart_count=self.restart_count)
            self._set_state(None, restart_count=self.restart_count)

    # -- 内部：恢复 / 信号 / 拉起 / 等待 ----------------------------------
    def _resume_consecutive(self) -> int | None:
        """从状态文件恢复连续失败计数；上轮已死信返回 None（不再拉起）。

        上轮最后一次运行达到稳定时长则计数清零；否则沿用计数，避免监管
        进程自身被重拉后计数归零、无限热循环。
        """
        prior = read_status(self.state_dir, self.name)
        if prior is None:
            return 0
        if prior.get("state") == STATE_DEAD:
            with self._state_lock:
                self._state.update(
                    {
                        "state": STATE_DEAD,
                        "consecutive_failures": _sv.judged_count_or_zero(
                            prior.get("consecutive_failures")),
                        "last_exit_reason": _sv.clean_text_or_none(
                            prior.get("last_exit_reason")),
                        "last_exit_code": _sv.clean_exit_code(
                            prior.get("last_exit_code")),
                        "dead_lettered_at": _sv.clean_text_or_none(
                            prior.get("dead_lettered_at")),
                    }
                )
            self._persist()
            return None
        last_run = _sv.judged_seconds_or_none(prior.get("last_run_seconds"))
        if last_run is not None and last_run >= self.stable_seconds:
            return 0
        return _sv.judged_count_or_zero(prior.get("consecutive_failures"))

    def _install_signal_handlers(self) -> dict[int, Any]:
        """装 SIGINT/SIGTERM/SIGBREAK 处理函数，返回原处理函数以便恢复。"""
        if threading.current_thread() is not threading.main_thread():
            return {}
        previous: dict[int, Any] = {}

        def _handler(signum, _frame) -> None:
            logger.info("supervisor %s: signal %s received, stopping", self.name, signum)
            self._stop_event.set()

        for sig_name in ("SIGINT", "SIGTERM", "SIGBREAK"):
            sig = getattr(signal, sig_name, None)
            if sig is None:
                continue
            try:
                previous[sig] = signal.getsignal(sig)
                signal.signal(sig, _handler)
            except (ValueError, OSError):
                logger.debug("cannot install handler for %s", sig_name)
        return previous

    @staticmethod
    def _restore_signal_handlers(previous: dict[int, Any]) -> None:
        for sig, handler in previous.items():
            with contextlib.suppress(ValueError, OSError):
                signal.signal(sig, handler)

    def _try_spawn(self) -> tuple[subprocess.Popen | None, BaseException | None]:
        kwargs: dict[str, Any] = {
            "stdin": subprocess.DEVNULL,
            "stdout": self._stdout,
            "stderr": self._stderr,
        }
        if os.name == "posix":
            kwargs["start_new_session"] = True
        else:
            flags = getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)
            if flags:
                kwargs["creationflags"] = flags
        try:
            return subprocess.Popen(self.command, **kwargs), None
        except Exception as exc:  # noqa: BLE001 - 拉起失败按一次崩溃计入退避
            logger.exception("supervisor %s: failed to spawn child", self.name)
            return None, exc

    def _terminate_child(self, proc: subprocess.Popen, sig: int) -> None:
        try:
            if os.name == "posix":
                os.killpg(os.getpgid(proc.pid), sig)
            else:
                proc.send_signal(sig)
        except (ProcessLookupError, PermissionError, OSError):
            with contextlib.suppress(Exception):  # 进程已死即成功
                proc.send_signal(sig)

    def _wait_child(self, proc: subprocess.Popen) -> int | None:
        """等子进程退出；停机请求到达时先 TERM 整个进程组，超时未退再 KILL。

        等待期间每 ``rss_sample_interval_seconds`` 采样一次子进程 RSS
        （/proc/<pid>/status 的 VmRSS / VmHWM）：VmHWM 本身就是启动以来
        的峰值，采样稀疏不丢峰值；最后一次采样即死亡报告的“最后心跳”。
        """
        term_sent_at: float | None = None
        kill_sent = False
        while True:
            returncode = proc.poll()
            if returncode is not None:
                return returncode
            self._sample_child_rss(proc)
            if self._stop_event.is_set():
                now = time.monotonic()
                if term_sent_at is None:
                    self._terminate_child(proc, signal.SIGTERM)
                    self._run_signal_sent = "SIGTERM"
                    term_sent_at = now
                elif not kill_sent and now - term_sent_at > self.stop_timeout_seconds:
                    logger.warning(
                        "supervisor %s: child pid=%s ignored SIGTERM for %.1fs; SIGKILL",
                        self.name,
                        proc.pid,
                        self.stop_timeout_seconds,
                    )
                    self._terminate_child(proc, signal.SIGKILL)
                    self._run_signal_sent = "SIGKILL"
                    kill_sent = True
            time.sleep(0.05)

    def _sample_child_rss(self, proc: subprocess.Popen) -> None:
        """采样一次子进程 RSS（节流到 rss_sample_interval_seconds）。"""
        now = time.monotonic()
        if now - self._last_sample_mono < self.rss_sample_interval_seconds:
            return
        self._last_sample_mono = now
        try:
            text = Path(f"/proc/{proc.pid}/status").read_text(encoding="utf-8")
        except OSError:
            return
        rss_kb: int | None = None
        peak_kb: int | None = None
        for line in text.splitlines():
            if line.startswith("VmRSS:"):
                with contextlib.suppress(ValueError, IndexError):
                    rss_kb = int(line.split()[1])
            elif line.startswith("VmHWM:"):
                with contextlib.suppress(ValueError, IndexError):
                    peak_kb = int(line.split()[1])
        if rss_kb is not None:
            self._run_rss_last_kb = rss_kb
            self._run_rss_sampled_at = _now_iso()
            self._run_heartbeat_at = self._run_rss_sampled_at
            self._run_heartbeat_content = f"alive, rss_kb={rss_kb}"
        if peak_kb is not None:
            self._run_rss_peak_kb = (
                peak_kb if self._run_rss_peak_kb is None else max(self._run_rss_peak_kb, peak_kb)
            )

    def _write_death_report(
        self,
        *,
        proc: subprocess.Popen | None,
        returncode: int | None,
        run_seconds: float,
        reason: str,
        spawn_error: BaseException | None,
    ) -> str | None:
        """监管侧写一份死亡报告；返回 JSON 路径，写失败返回 None。

        报告写失败只记日志，绝不拖垮监管循环（重启 / 退避 / 死信照常）。
        """
        if _DEATH_REPORT is None:
            return None
        stop_requested = self._stop_event.is_set()
        try:
            if proc is not None and returncode is not None and returncode < 0:
                exit_code: int | None = None
                signal_number: int | None = -returncode
            else:
                exit_code = returncode
                signal_number = None
            planned = False
            report_reason: str | None = None
            killed_by: str | None = None
            if stop_requested:
                planned = True
                if self._run_signal_sent == "SIGKILL":
                    report_reason = (
                        "supervisor stop: child ignored SIGTERM for "
                        f"{self.stop_timeout_seconds}s, escalated to SIGKILL"
                    )
                    killed_by = "process_supervisor (SIGTERM timeout escalation)"
                elif self._run_signal_sent == "SIGTERM":
                    report_reason = "supervisor stop: SIGTERM sent to child process group"
                    killed_by = "process_supervisor (graceful stop)"
                else:
                    report_reason = (
                        "supervisor stop requested; child exited on its own "
                        "before any signal was sent"
                    )
            report = _DEATH_REPORT.build_report(
                kind=self.process_kind,
                name=self.name,
                pid=proc.pid if proc is not None else None,
                command=_sv.judged_command(self.command),
                cwd=os.getcwd(),
                started_at=self._run_started_at,
                uptime_seconds=round(run_seconds, 3),
                exit_code=exit_code,
                signal_number=signal_number,
                planned=planned,
                reason=report_reason,
                killed_by=killed_by,
                spawn_error=(_sv.clean_text_or_none(str(spawn_error))
                             if spawn_error is not None else None),
                rss_peak_kb=self._run_rss_peak_kb,
                rss_last_kb=self._run_rss_last_kb,
                rss_limit_kb=self.rss_limit_kb,
                rss_sampled_at=self._run_rss_sampled_at,
                last_heartbeat_at=self._run_heartbeat_at,
                last_heartbeat_content=self._run_heartbeat_content,
                last_heartbeat_source="supervisor-rss-sample",
                log_file=self.log_file,
                writer="process_supervisor",
            )
            report_dir = (
                self.death_report_dir
                if self.death_report_dir is not None
                else _DEATH_REPORT.default_report_dir()
            )
            path = _DEATH_REPORT.write_report(report_dir, report)
            logger.info(
                "supervisor %s: death report written: %s (located=%s)",
                self.name,
                path,
                report["diagnosis"]["located"],
            )
            return str(path)
        except Exception:  # noqa: BLE001 - 报告写失败不拖垮监管
            logger.exception("supervisor %s: failed to write death report (%s)", self.name, reason)
            return None

    def _dead_letter(self, reason: str) -> None:
        snapshot = self.status()
        self._set_state(
            STATE_DEAD,
            pid=None,
            dead_lettered_at=_now_iso(),
            event="dead_letter",
            reason=reason,
        )
        logger.error(
            "supervisor %s: %d consecutive failures (%s); giving up, "
            "dead-lettered -- will NOT restart until an operator restarts it",
            self.name,
            self.max_consecutive_failures,
            reason,
        )
        fire_dead_letter_hooks(self._dead_letter_hooks, self.status())
        self._audit(
            "supervisor.dead_letter",
            "dead_letter",
            {
                "reason": reason,
                "consecutive_failures": snapshot.get("consecutive_failures"),
                "restart_count": snapshot.get("restart_count"),
                "last_exit_code": snapshot.get("last_exit_code"),
            },
        )

    # -- 内部：状态写盘 / 审计 --------------------------------------------
    def _record_history(self, event: str, **details: Any) -> None:
        if "reason" in details:
            details["reason"] = _sv.clean_text_or_none(details["reason"])
        with self._state_lock:
            history = self._state.setdefault("history", [])
            history.append({"at": _now_iso(), "event": event, **details})
            del history[: max(0, len(history) - MAX_HISTORY_ENTRIES)]
        self._persist()

    def _set_state(self, state: str | None, *, event: str | None = None, **fields: Any) -> None:
        for key in ("last_exit_reason", "reason"):
            if key in fields:
                fields[key] = _sv.clean_text_or_none(fields[key])
        with self._state_lock:
            if state is not None:
                self._state["state"] = state
            self._state.update(fields)
            if event is not None:
                history = self._state.setdefault("history", [])
                history.append({"at": _now_iso(), "event": event, **fields})
                del history[: max(0, len(history) - MAX_HISTORY_ENTRIES)]
        self._persist()

    def _persist(self) -> None:
        path = self.state_dir / f"{self.name}.json"
        payload = json.dumps(_sv.judged_state(dict(self._state)) or {},
                             ensure_ascii=False, indent=2, allow_nan=False)
        from src.common.atomic_write import atomic_write_text

        atomic_write_text(path, payload)

    def _audit(self, action: str, outcome: str, details: dict[str, Any]) -> None:
        if self._audit_sink is None:
            return
        details = dict(details)
        if "command" in details:
            details["command"] = _sv.judged_command(details["command"])
        if "reason" in details:
            details["reason"] = _sv.clean_text_or_none(details["reason"])
        try:
            self._audit_sink(action, outcome, details)
        except Exception:  # noqa: BLE001 - 审计写失败只记 ERROR（同 local_scheduler）
            logger.exception("supervisor %s: audit write failed (action=%s)", self.name, action)


# -- CLI ---------------------------------------------------------------------


def _env_float(name: str, default: float) -> float:
    raw = os.environ.get(name)
    if raw is None or raw == "":
        return default
    parsed = _sv.parse_env_float(raw)
    if parsed is None:
        logger.warning("supervisor: ignoring invalid %s, using default", name)
        return default
    return parsed


def _env_int(name: str, default: int) -> int:
    raw = os.environ.get(name)
    if raw is None or raw == "":
        return default
    parsed = _sv.parse_env_int(raw)
    if parsed is None:
        logger.warning("supervisor: ignoring invalid %s, using default", name)
        return default
    return parsed


def _cli_audit_sink() -> AuditSink | None:
    """AUDIT_DB_PATH 在位时才接审计；缺失则只记日志，不拒绝启动。"""
    if not os.environ.get("AUDIT_DB_PATH"):
        return None
    try:
        from src.workers._support import audit as _audit
    except Exception:  # noqa: BLE001 - 审计不可用时退化为纯日志
        logger.exception("supervisor: audit sink unavailable, continuing without audit")
        return None

    def _sink(action: str, outcome: str, details: dict[str, Any]) -> None:
        _audit(action, outcome, details)

    return _sink


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="jarvis-supervisor",
        description="Supervise one process: auto-restart on crash with "
        "exponential backoff, a consecutive-failure cap, and dead-letter.",
    )
    sub = parser.add_subparsers(dest="mode", required=True)
    sup = sub.add_parser("supervise", help="run and supervise a child command")
    sup.add_argument("--name", required=True, help="program name (state file key)")
    sup.add_argument("--state-dir", default=None, help="state file dir (default: see module doc)")
    sup.add_argument(
        "--kind",
        default=None,
        choices=["gateway", "runner", "worker", "scheduler", "watchdog", "other"],
        help="process kind for death reports (default: worker)",
    )
    sup.add_argument(
        "--death-report-dir",
        default=None,
        help="death report dir (default: $JARVIS_DEATH_REPORT_DIR / $JARVIS_DATA_ROOT/death-reports)",
    )
    sup.add_argument(
        "--log-file",
        default=None,
        help="child log file to tail (last 50 lines) into death reports",
    )
    sup.add_argument(
        "--rss-limit-kb",
        type=int,
        default=None,
        help="RSS limit in KB, recorded in death reports for OOM diagnosis",
    )
    sup.add_argument("--backoff-base", type=float, default=None)
    sup.add_argument("--backoff-multiplier", type=float, default=None)
    sup.add_argument("--backoff-max", type=float, default=None)
    sup.add_argument("--max-consecutive-failures", type=int, default=None)
    sup.add_argument("--stable-seconds", type=float, default=None)
    sup.add_argument("--stop-timeout", type=float, default=None)
    sup.add_argument(
        "child",
        nargs=argparse.REMAINDER,
        help="child command to supervise (after --)",
    )
    status = sub.add_parser("status", help="print a supervised program's state file")
    status.add_argument("--name", required=True)
    status.add_argument("--state-dir", default=None)
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv_or_raise(argv))
    logging.basicConfig(level=logging.INFO)
    if args.mode == "status":
        state_dir = Path(args.state_dir) if args.state_dir else default_state_dir()
        state = read_status(state_dir, args.name)
        if state is None:
            print(f"no supervisor state for {args.name} in {state_dir}", file=sys.stderr)
            return 1
        print(json.dumps(state, ensure_ascii=False, indent=2))
        return 0
    child = list(args.child[1:]) if args.child and args.child[0] == "--" \
        else list(args.child or [])
    if not child:
        parser.error("supervise needs a child command after --")
    try:
        supervisor = _build_supervisor(args, child)
    except ValueError as exc:
        parser.error(str(exc))
    return supervisor.run()


def _build_supervisor(args, child) -> ProcessSupervisor:
    return ProcessSupervisor(
        child,
        name=args.name,
        state_dir=Path(args.state_dir) if args.state_dir else None,
        process_kind=args.kind or os.environ.get("JARVIS_SUPERVISOR_KIND", "worker"),
        death_report_dir=(
            Path(args.death_report_dir)
            if args.death_report_dir
            else (
                Path(os.environ["JARVIS_SUPERVISOR_DEATH_REPORT_DIR"])
                if os.environ.get("JARVIS_SUPERVISOR_DEATH_REPORT_DIR")
                else None
            )
        ),
        log_file=(
            Path(args.log_file)
            if args.log_file
            else (
                Path(os.environ["JARVIS_SUPERVISOR_LOG_FILE"])
                if os.environ.get("JARVIS_SUPERVISOR_LOG_FILE")
                else None
            )
        ),
        rss_limit_kb=(
            args.rss_limit_kb
            if args.rss_limit_kb is not None
            else _sv.clean_rss_limit_kb(
                _env_int("JARVIS_SUPERVISOR_RSS_LIMIT_KB", 0) or None)
        ),
        backoff_base=(
            args.backoff_base
            if args.backoff_base is not None
            else _env_float("JARVIS_SUPERVISOR_BACKOFF_BASE_SECONDS", DEFAULT_BACKOFF_BASE_SECONDS)
        ),
        backoff_multiplier=(
            args.backoff_multiplier
            if args.backoff_multiplier is not None
            else _env_float("JARVIS_SUPERVISOR_BACKOFF_MULTIPLIER", DEFAULT_BACKOFF_MULTIPLIER)
        ),
        backoff_max=(
            args.backoff_max
            if args.backoff_max is not None
            else _env_float("JARVIS_SUPERVISOR_BACKOFF_MAX_SECONDS", DEFAULT_BACKOFF_MAX_SECONDS)
        ),
        max_consecutive_failures=(
            args.max_consecutive_failures
            if args.max_consecutive_failures is not None
            else _env_int(
                "JARVIS_SUPERVISOR_MAX_CONSECUTIVE_FAILURES", DEFAULT_MAX_CONSECUTIVE_FAILURES
            )
        ),
        stable_seconds=(
            args.stable_seconds
            if args.stable_seconds is not None
            else _env_float("JARVIS_SUPERVISOR_STABLE_SECONDS", DEFAULT_STABLE_SECONDS)
        ),
        stop_timeout_seconds=(
            args.stop_timeout
            if args.stop_timeout is not None
            else _env_float("JARVIS_SUPERVISOR_STOP_TIMEOUT_SECONDS", DEFAULT_STOP_TIMEOUT_SECONDS)
        ),
        audit_sink=_cli_audit_sink(),
    )


if __name__ == "__main__":
    sys.exit(main())
