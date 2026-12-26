"""进程登记（适配 Hermes process_registry 的 ownership/termination 面）。

只登记本权威启动的子进程（pid + space/bot/session 归属），供急停与
会话关闭时按 Space 精确终止；不做 PTY/winpty（上游 process_registry
主体耦合 ptyprocess/winpty 与 gateway，登记为后续清除/移植项）。
跨 Space 终止拒绝：登记归属与请求 space 不一致不杀。
"""
from __future__ import annotations

import os
import signal
import subprocess
import threading
import time
from typing import Dict, List, Optional


class ProcessRegistry:
    def __init__(self):
        self._lock = threading.Lock()
        self._procs: Dict[int, dict] = {}

    def register(self, proc: subprocess.Popen, *, space_id: str,
                 bot_key: str = "", session_id: str = "") -> int:
        from src.common.terminal_value import (
            optional_terminal_id, pid_or_none, terminal_id_or_none)

        judged_space = terminal_id_or_none(space_id)
        judged_bot = optional_terminal_id(bot_key)
        judged_session = optional_terminal_id(session_id)
        pid = pid_or_none(getattr(proc, "pid", None))
        if judged_space is None:
            raise PermissionError("space_required: process has no space_id")
        if judged_bot is None or judged_session is None or pid is None:
            raise PermissionError("process registration shape invalid")
        with self._lock:
            if len(self._procs) >= 1000:
                for dead in [k for k, v in self._procs.items()
                             if v["_proc"].poll() is not None]:
                    self._procs.pop(dead, None)
            self._procs[pid] = {
                "pid": pid, "space_id": judged_space,
                "bot_key": judged_bot, "session_id": judged_session,
                "started_at": time.time(), "_proc": proc,
            }
        return pid

    def unregister(self, pid: int) -> None:
        from src.common.terminal_value import pid_or_none

        judged = pid_or_none(pid)
        if judged is None:
            return
        with self._lock:
            self._procs.pop(judged, None)

    def list(self, *, space_id: Optional[str] = None) -> List[dict]:
        from src.common.terminal_value import terminal_id_or_none

        judged = None if space_id is None else terminal_id_or_none(space_id)
        if space_id is not None and judged is None:
            return []
        with self._lock:
            rows = [dict(v) for v in self._procs.values()
                    if judged is None or v["space_id"] == judged]
        for row in rows:
            row.pop("_proc", None)
        return rows

    def terminate(self, pid: int, *, space_id: str,
                  grace_seconds: float = 2.0) -> bool:
        """终止登记进程（先进程组 TERM、宽限后 KILL）；跨 Space 拒绝。"""
        from src.common.terminal_value import (
            grace_seconds as judged_grace, pid_or_none, terminal_id_or_none)

        judged_pid = pid_or_none(pid)
        if judged_pid is None:
            return False
        pid = judged_pid
        grace_seconds = judged_grace(grace_seconds)
        with self._lock:
            row = self._procs.get(pid)
        if row is None:
            return False
        if row["space_id"] != terminal_id_or_none(space_id):
            raise PermissionError(
                f"cross_space: process {pid} belongs to {row['space_id']}")
        proc = row["_proc"]
        if proc.poll() is not None:
            self.unregister(pid)
            return True
        try:
            if os.name == "posix":
                os.killpg(os.getpgid(proc.pid), signal.SIGTERM)
            else:
                proc.terminate()
        except (ProcessLookupError, PermissionError, OSError):
            try:
                proc.terminate()
            except Exception:
                pass
        try:
            proc.wait(timeout=grace_seconds)
        except subprocess.TimeoutExpired:
            try:
                if os.name == "posix":
                    os.killpg(os.getpgid(proc.pid), signal.SIGKILL)
                else:
                    proc.kill()
            except (ProcessLookupError, PermissionError, OSError):
                try:
                    proc.kill()
                except Exception:
                    pass
            try:
                proc.wait(timeout=2.0)
            except Exception:
                pass
        self.unregister(pid)
        return True

    def terminate_space(self, space_id: str) -> int:
        """急停：终止某 Space 全部登记进程，返回终止数。"""
        killed = 0
        for row in self.list(space_id=space_id):
            if self.terminate(row["pid"], space_id=space_id):
                killed += 1
        return killed


_default_registry = ProcessRegistry()


def get_process_registry() -> ProcessRegistry:
    return _default_registry
