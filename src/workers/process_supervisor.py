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
"""

from __future__ import annotations

import argparse
import contextlib
import json
import logging
import os
import signal
import subprocess
import sys
import tempfile
import threading
import time
from collections.abc import Callable, Sequence
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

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
DeadLetterHook = Callable[[dict[str, Any]], None]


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
    if failures < 1:
        raise ValueError("failures must be >= 1")
    if base < 0 or max_delay < 0:
        raise ValueError("backoff delays must be >= 0")
    if multiplier < 1:
        raise ValueError("backoff_multiplier must be >= 1")
    return min(base * (multiplier ** (failures - 1)), max_delay)


def default_state_dir() -> Path:
    """状态文件目录：显式 env > workspace > 系统临时目录。"""
    explicit = os.environ.get("JARVIS_SUPERVISOR_STATE_DIR")
    if explicit:
        return Path(explicit)
    workspace = os.environ.get("JARVIS_WORKSPACE_ROOT")
    if workspace:
        return Path(workspace) / "run" / "supervisor"
    return Path(tempfile.gettempdir()) / "jarvis-supervisor"


def _now_iso() -> str:
    return datetime.now(UTC).isoformat().replace("+00:00", "Z")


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
    """读某被监管程序的状态文件；不存在返回 None（不是异常）。"""
    path = Path(state_dir) / f"{name}.json"
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return None
    except (OSError, ValueError):
        logger.exception("cannot read supervisor state file %s", path)
        return None


class ProcessSupervisor:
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
    ) -> None:
        if not name:
            raise ValueError("name must not be empty")
        command = [str(c) for c in command]
        if not command:
            raise ValueError("command must not be empty")
        if backoff_base < 0 or backoff_max < 0:
            raise ValueError("backoff delays must be >= 0")
        if backoff_multiplier < 1:
            raise ValueError("backoff_multiplier must be >= 1")
        if max_consecutive_failures < 1:
            raise ValueError("max_consecutive_failures must be >= 1")
        if stable_seconds < 0:
            raise ValueError("stable_seconds must be >= 0")
        if stop_timeout_seconds <= 0:
            raise ValueError("stop_timeout_seconds must be > 0")
        self.command = command
        self.name = name
        self.state_dir = Path(state_dir) if state_dir is not None else default_state_dir()
        self.backoff_base = float(backoff_base)
        self.backoff_multiplier = float(backoff_multiplier)
        self.backoff_max = float(backoff_max)
        self.max_consecutive_failures = int(max_consecutive_failures)
        self.stable_seconds = float(stable_seconds)
        self.stop_timeout_seconds = float(stop_timeout_seconds)
        self._stdout = stdout
        self._stderr = stderr
        self._audit_sink = audit_sink
        self._dead_letter_hooks: list[DeadLetterHook] = []
        self._stop_event = threading.Event()
        self._state_lock = threading.Lock()
        self._child: subprocess.Popen | None = None
        self.restart_count = 0
        self.state_dir.mkdir(parents=True, exist_ok=True)
        self._state: dict[str, Any] = {
            "name": name,
            "command": list(command),
            "state": STATE_STOPPED,
            "pid": None,
            "restart_count": 0,
            "consecutive_failures": 0,
            "last_exit_code": None,
            "last_exit_reason": None,
            "last_started_at": None,
            "last_ended_at": None,
            "last_run_seconds": None,
            "next_restart_at": None,
            "next_delay_seconds": None,
            "dead_lettered_at": None,
            "history": [],
        }

    # -- 对外接口 ---------------------------------------------------------
    def on_dead_letter(self, hook: DeadLetterHook) -> None:
        """注册死信钩子（上限耗尽时调用，入参为当时的状态快照）。"""
        if not callable(hook):
            raise ValueError("on_dead_letter() needs a callable")
        self._dead_letter_hooks.append(hook)

    @property
    def child_pid(self) -> int | None:
        child = self._child
        return child.pid if child is not None else None

    def status(self) -> dict[str, Any]:
        """当前状态快照（与状态文件同构）。"""
        with self._state_lock:
            return json.loads(json.dumps(self._state))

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
            " ".join(self.command),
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
                "command": list(self.command),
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
            self._set_state(
                None,
                last_ended_at=_now_iso(),
                last_run_seconds=round(run_seconds, 3),
                last_exit_code=returncode,
                last_exit_reason=reason,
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
                        "consecutive_failures": int(prior.get("consecutive_failures") or 0),
                        "last_exit_reason": prior.get("last_exit_reason"),
                        "last_exit_code": prior.get("last_exit_code"),
                        "dead_lettered_at": prior.get("dead_lettered_at"),
                    }
                )
            self._persist()
            return None
        last_run = prior.get("last_run_seconds")
        if last_run is not None and float(last_run) >= self.stable_seconds:
            return 0
        return int(prior.get("consecutive_failures") or 0)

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
        """等子进程退出；停机请求到达时先 TERM 整个进程组，超时未退再 KILL。"""
        term_sent_at: float | None = None
        kill_sent = False
        while True:
            returncode = proc.poll()
            if returncode is not None:
                return returncode
            if self._stop_event.is_set():
                now = time.monotonic()
                if term_sent_at is None:
                    self._terminate_child(proc, signal.SIGTERM)
                    term_sent_at = now
                elif not kill_sent and now - term_sent_at > self.stop_timeout_seconds:
                    logger.warning(
                        "supervisor %s: child pid=%s ignored SIGTERM for %.1fs; SIGKILL",
                        self.name,
                        proc.pid,
                        self.stop_timeout_seconds,
                    )
                    self._terminate_child(proc, signal.SIGKILL)
                    kill_sent = True
            time.sleep(0.05)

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
        for hook in list(self._dead_letter_hooks):
            try:
                hook(self.status())
            except Exception:  # noqa: BLE001 - 钩子失败不拖垮死信本身
                logger.exception("supervisor %s: dead-letter hook failed", self.name)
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
        with self._state_lock:
            history = self._state.setdefault("history", [])
            history.append({"at": _now_iso(), "event": event, **details})
            del history[: max(0, len(history) - MAX_HISTORY_ENTRIES)]
        self._persist()

    def _set_state(self, state: str | None, *, event: str | None = None, **fields: Any) -> None:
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
        payload = json.dumps(self._state, ensure_ascii=False, indent=2)
        tmp_path = path.with_name(f".{self.name}.json.tmp-{os.getpid()}")
        with open(tmp_path, "w", encoding="utf-8") as fh:
            fh.write(payload)
        os.replace(tmp_path, path)

    def _audit(self, action: str, outcome: str, details: dict[str, Any]) -> None:
        if self._audit_sink is None:
            return
        try:
            self._audit_sink(action, outcome, details)
        except Exception:  # noqa: BLE001 - 审计写失败只记 ERROR（同 local_scheduler）
            logger.exception("supervisor %s: audit write failed (action=%s)", self.name, action)


# -- CLI ---------------------------------------------------------------------


def _env_float(name: str, default: float) -> float:
    raw = os.environ.get(name)
    if raw is None or raw == "":
        return default
    return float(raw)


def _env_int(name: str, default: int) -> int:
    raw = os.environ.get(name)
    if raw is None or raw == "":
        return default
    return int(raw)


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
    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.INFO)
    if args.mode == "status":
        state_dir = Path(args.state_dir) if args.state_dir else default_state_dir()
        state = read_status(state_dir, args.name)
        if state is None:
            print(f"no supervisor state for {args.name} in {state_dir}", file=sys.stderr)
            return 1
        print(json.dumps(state, ensure_ascii=False, indent=2))
        return 0
    child = [c for c in args.child if c != "--"] if args.child else []
    if not child:
        parser.error("supervise needs a child command after --")
    supervisor = ProcessSupervisor(
        child,
        name=args.name,
        state_dir=Path(args.state_dir) if args.state_dir else None,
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
    return supervisor.run()


if __name__ == "__main__":
    sys.exit(main())
