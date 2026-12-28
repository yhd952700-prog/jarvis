"""本地终端环境（适配 Hermes terminal_backends/local + environment 本地面）。

执行口径（与旧 BotTerminalService 等价且更严）：
- argv-only（shell=False），shell 元字符是字面参数，绝不解释；
- cwd 必须在本 Space 工作目录内（workspace.resolve_inside）；
- 子进程环境经 env_policy 剥密钥，vault 注入值只在执行瞬间进 env，
  输出按值擦除明文；
- 超时钳制 [1, MAX]，超时杀整个进程组（posix start_new_session）；
- stdout/stderr 各 capped MAX_OUTPUT_BYTES + truncated 明示，
  文本经 Hermes text_sanitize 去 ANSI/TAG/bidi（fail-open 到原文）；
- 进程登记进 process_registry（归属 space/bot/session），供急停。
这不是 OS 沙箱，也从不如此宣称；闸是 flag + Space + 逐命令审批。
"""
from __future__ import annotations

import os
import subprocess
import time
from typing import Any, Dict, List, Optional

from src.computer.terminal.config import (
    DEFAULT_TIMEOUT_SECONDS,
    MAX_OUTPUT_BYTES,
    TerminalConfig,
)
from src.common.size_value import clamped_size
from src.computer.terminal.env_policy import child_env, scrub_secret_values
from src.computer.terminal.process_registry import get_process_registry
from src.computer.terminal.scope import TerminalScope, bind_scope, require_scope
from src.computer.terminal.workspace import resolve_inside


def _secret_overlap(secret_values) -> int:
    overlap = 0
    try:
        from itertools import islice

        items = [secret_values] if isinstance(secret_values, str) \
            else list(islice(iter(secret_values), 1000))
    except Exception:
        return 0
    for value in items:
        if isinstance(value, str):
            overlap = max(overlap, len(str.__str__(value).encode(
                "utf-8", "replace")))
    return min(overlap, 262144)


def cap_output(data: bytes, *, secret_values=(),
               max_bytes: int = MAX_OUTPUT_BYTES,
               total_bytes: Optional[int] = None) -> Dict[str, Any]:
    from src.common.terminal_value import output_bytes_or_none

    judged = output_bytes_or_none(data)
    if judged is None:
        return {"text": "", "truncated": False, "bytes": 0}
    data = judged
    limit = clamped_size(max_bytes, default=MAX_OUTPUT_BYTES,
                         low=1, high=MAX_OUTPUT_BYTES)
    total = len(data) if type(total_bytes) is not int \
        or total_bytes < len(data) else total_bytes
    truncated = total > limit
    # Decode past the cap by the longest secret so a secret
    # straddling the boundary is scrubbed whole, never leaked
    # as a partial prefix (terminal-check-f).
    overlap = _secret_overlap(secret_values)
    text = data[:limit + overlap].decode("utf-8", errors="replace")
    try:
        from src.integrations.hermes.text_sanitize import (
            sanitize_display_text,
            strip_tool_metadata_text,
            text_sanitize_enabled,
        )

        if text_sanitize_enabled():
            text = strip_tool_metadata_text(sanitize_display_text(text))
    except Exception:  # noqa: BLE001 - optional port; pre-wire text stands
        pass
    text = scrub_secret_values(text, secret_values)
    text = text.encode("utf-8", "replace")[:limit].decode(
        "utf-8", errors="replace")
    return {"text": text, "truncated": truncated, "bytes": total}


# 旧测试面兼容名（调用方已迁本权威，旧模块删除后此名只在本权威内）。
_cap_output = cap_output



def _kill_child(proc) -> None:
    """Kill a spawned child (group on posix) and reap it."""
    try:
        if os.name == "posix":
            os.killpg(os.getpgid(proc.pid), 9)
        else:
            proc.kill()
    except Exception:
        try:
            proc.kill()
        except Exception:
            pass
    try:
        proc.wait(timeout=2.0)
    except Exception:
        pass


class LocalEnvironment:
    """Hermes BaseEnvironment 的本地面：execute(argv) -> 结果 dict。"""

    backend = "local"

    def __init__(self, *, workspace, space_id: str, bot_key: str = "",
                 session_id: str = "", config: Optional[TerminalConfig] = None,
                 registry=None):
        from src.common.terminal_value import (
            optional_terminal_id, path_or_none, terminal_id_or_none)

        judged_space = terminal_id_or_none(space_id)
        judged_bot = optional_terminal_id(bot_key)
        judged_session = optional_terminal_id(session_id)
        judged_ws = path_or_none(workspace)
        if judged_space is None:
            raise PermissionError("space_required: local env has no space_id")
        if judged_bot is None or judged_session is None or judged_ws is None:
            raise PermissionError("local env identity/workspace invalid")
        if config is not None and not isinstance(config, TerminalConfig):
            raise ValueError("terminal config invalid")
        self.workspace = judged_ws.resolve()
        self.space_id = judged_space
        self.bot_key = judged_bot
        self.session_id = judged_session
        self.config = config or TerminalConfig()
        self._registry = registry or get_process_registry()

    def execute(self, argv: List[str], timeout_seconds: Optional[float] = None,
                *, cwd: Optional[str] = None,
                injected_env: Optional[Dict[str, str]] = None) -> Dict[str, Any]:
        from src.common.terminal_value import (
            argv_or_none, env_map_or_none, terminal_timeout_or_none)

        judged_argv = argv_or_none(argv)
        if judged_argv is None:
            raise ValueError("argv 无效")
        argv = judged_argv
        # Re-judge config at use: a tampered config field crashed
        # float() or widened limits after construction
        # (terminal-check-f).
        from src.common.terminal_value import (
            config_output_bytes_or_none, config_timeout_or_none)

        max_timeout = config_timeout_or_none(
            getattr(self.config, "max_timeout_seconds", None))
        max_output = config_output_bytes_or_none(
            getattr(self.config, "max_output_bytes", None))
        if max_timeout is None or max_output is None:
            raise ValueError("terminal config invalid")
        timeout = terminal_timeout_or_none(
            timeout_seconds, default=DEFAULT_TIMEOUT_SECONDS, low=1.0,
            high=max_timeout)
        if timeout is None:
            raise ValueError("timeout_seconds 无效")
        judged_injected = env_map_or_none(injected_env)
        if judged_injected is None:
            raise ValueError("injected_env 无效")
        workdir = resolve_inside(self.workspace, cwd)
        secret_values = list(judged_injected.values())
        env = child_env(injected=judged_injected)
        scope = TerminalScope(space_id=self.space_id, bot_key=self.bot_key,
                              session_id=self.session_id)
        started = time.monotonic()
        with bind_scope(scope):
            require_scope(self.space_id)
            try:
                proc = subprocess.Popen(
                    argv, shell=False,
                    stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                    cwd=str(workdir), env=env,
                    start_new_session=(os.name == "posix"))
            except OSError as exc:  # binary missing / not executable
                return {"exit_code": None, "timed_out": False,
                        "stdout": cap_output(b"", secret_values=secret_values,
                                             max_bytes=max_output),
                        "stderr": cap_output(str(exc).encode(),
                                             secret_values=secret_values,
                                             max_bytes=max_output),
                        "duration_ms": int((time.monotonic() - started) * 1000)}
            # Bounded capture (terminal-check-f): drain both pipes
            # keeping only cap+secret-overlap bytes, counting the
            # rest -- communicate() captured unbounded output
            # (50MB probe) before the presentation cap.
            keep = MAX_OUTPUT_BYTES + _secret_overlap(secret_values)
            sinks = {"stdout": [bytearray(), 0], "stderr": [bytearray(), 0]}

            def drain(stream, sink):
                try:
                    while True:
                        chunk = stream.read1(65536)
                        if not chunk:
                            break
                        sink[1] += len(chunk)
                        room = keep - len(sink[0])
                        if room > 0:
                            sink[0] += chunk[:room]
                except Exception:
                    pass

            import threading

            readers = [threading.Thread(
                target=drain, args=(proc.stdout, sinks["stdout"]),
                daemon=True),
                threading.Thread(
                    target=drain, args=(proc.stderr, sinks["stderr"]),
                    daemon=True)]
            for reader in readers:
                reader.start()
            try:
                self._registry.register(proc, space_id=self.space_id,
                                        bot_key=self.bot_key,
                                        session_id=self.session_id)
            except Exception:
                # Registration failure must not leak the spawned
                # child running unregistered (terminal-check-f).
                _kill_child(proc)
                for reader in readers:
                    reader.join(timeout=2.0)
                raise
            try:
                code = proc.wait(timeout=timeout)
                timed_out = False
            except subprocess.TimeoutExpired:
                try:
                    self._registry.terminate(
                        proc.pid, space_id=self.space_id,
                        grace_seconds=1.0)
                except Exception:
                    _kill_child(proc)
                code, timed_out = None, True
            except Exception:
                # Never leave a spawned child running on a wait
                # failure (NaN timeout once did).
                try:
                    self._registry.terminate(
                        proc.pid, space_id=self.space_id,
                        grace_seconds=1.0)
                except Exception:
                    _kill_child(proc)
                raise
            finally:
                try:
                    self._registry.unregister(proc.pid)
                except Exception:
                    pass
            for reader in readers:
                reader.join(timeout=2.0)
        return {"exit_code": code, "timed_out": timed_out,
                "stdout": cap_output(bytes(sinks["stdout"][0]),
                                     secret_values=secret_values,
                                     max_bytes=max_output,
                                     total_bytes=sinks["stdout"][1]),
                "stderr": cap_output(bytes(sinks["stderr"][0]),
                                     secret_values=secret_values,
                                     max_bytes=max_output,
                                     total_bytes=sinks["stderr"][1]),
                "duration_ms": int((time.monotonic() - started) * 1000)}


def default_runner(argv: List[str], timeout_seconds: float, *,
                   workspace=None, space_id: str = "",
                   bot_key: str = "", session_id: str = "",
                   injected_env: Optional[Dict[str, str]] = None) -> Dict[str, Any]:
    """无会话的本地执行入口；缺 space/workspace fail-closed。"""
    from src.common.terminal_value import terminal_id_or_none

    if workspace is None or terminal_id_or_none(space_id) is None:
        raise PermissionError(
            "space_required: terminal execution needs space_id + workspace")
    env = LocalEnvironment(workspace=workspace, space_id=space_id,
                           bot_key=bot_key, session_id=session_id)
    return env.execute(argv, timeout_seconds, injected_env=injected_env)


_default_runner = default_runner
