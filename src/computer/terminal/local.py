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
from pathlib import Path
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


def cap_output(data: bytes, *, secret_values=(),
               max_bytes: int = MAX_OUTPUT_BYTES) -> Dict[str, Any]:
    limit = clamped_size(max_bytes, default=MAX_OUTPUT_BYTES,
                         low=1, high=MAX_OUTPUT_BYTES)
    truncated = len(data) > limit
    text = data[:limit].decode("utf-8", errors="replace")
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
    return {"text": text, "truncated": truncated, "bytes": len(data)}


# 旧测试面兼容名（调用方已迁本权威，旧模块删除后此名只在本权威内）。
_cap_output = cap_output


class LocalEnvironment:
    """Hermes BaseEnvironment 的本地面：execute(argv) -> 结果 dict。"""

    backend = "local"

    def __init__(self, *, workspace, space_id: str, bot_key: str = "",
                 session_id: str = "", config: Optional[TerminalConfig] = None,
                 registry=None):
        if not str(space_id or "").strip():
            raise PermissionError("space_required: local env has no space_id")
        self.workspace = Path(workspace).resolve()
        self.space_id = str(space_id)
        self.bot_key = str(bot_key or "")
        self.session_id = str(session_id or "")
        self.config = config or TerminalConfig()
        self._registry = registry or get_process_registry()

    def execute(self, argv: List[str], timeout_seconds: Optional[float] = None,
                *, cwd: Optional[str] = None,
                injected_env: Optional[Dict[str, str]] = None) -> Dict[str, Any]:
        if not argv:
            raise ValueError("argv 不能为空")
        timeout = (DEFAULT_TIMEOUT_SECONDS if timeout_seconds is None
                   else float(timeout_seconds))
        timeout = min(max(timeout, 1.0),
                      float(self.config.max_timeout_seconds))
        workdir = resolve_inside(self.workspace, cwd)
        secret_values = list((injected_env or {}).values())
        env = child_env(injected=injected_env)
        scope = TerminalScope(space_id=self.space_id, bot_key=self.bot_key,
                              session_id=self.session_id)
        started = time.monotonic()
        with bind_scope(scope):
            require_scope(self.space_id)
            try:
                proc = subprocess.Popen(
                    [str(a) for a in argv], shell=False,
                    stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                    cwd=str(workdir), env=env,
                    start_new_session=(os.name == "posix"))
            except OSError as exc:  # binary missing / not executable
                return {"exit_code": None, "timed_out": False,
                        "stdout": cap_output(b"", secret_values=secret_values,
                                             max_bytes=self.config.max_output_bytes),
                        "stderr": cap_output(str(exc).encode(),
                                             secret_values=secret_values,
                                             max_bytes=self.config.max_output_bytes),
                        "duration_ms": int((time.monotonic() - started) * 1000)}
            self._registry.register(proc, space_id=self.space_id,
                                    bot_key=self.bot_key,
                                    session_id=self.session_id)
            try:
                out, err = proc.communicate(timeout=timeout)
                code, timed_out = proc.returncode, False
            except subprocess.TimeoutExpired:
                self._registry.terminate(proc.pid, space_id=self.space_id,
                                         grace_seconds=1.0)
                try:
                    out, err = proc.communicate(timeout=2.0)
                except Exception:
                    out, err = b"", b""
                code, timed_out = None, True
            finally:
                self._registry.unregister(proc.pid)
        return {"exit_code": code, "timed_out": timed_out,
                "stdout": cap_output(out or b"", secret_values=secret_values,
                                     max_bytes=self.config.max_output_bytes),
                "stderr": cap_output(err or b"", secret_values=secret_values,
                                     max_bytes=self.config.max_output_bytes),
                "duration_ms": int((time.monotonic() - started) * 1000)}


def default_runner(argv: List[str], timeout_seconds: float, *,
                   workspace=None, space_id: str = "",
                   bot_key: str = "", session_id: str = "",
                   injected_env: Optional[Dict[str, str]] = None) -> Dict[str, Any]:
    """无会话的本地执行入口；缺 space/workspace fail-closed。"""
    if workspace is None or not str(space_id or "").strip():
        raise PermissionError(
            "space_required: terminal execution needs space_id + workspace")
    env = LocalEnvironment(workspace=workspace, space_id=space_id,
                           bot_key=bot_key, session_id=session_id)
    return env.execute(argv, timeout_seconds, injected_env=injected_env)


_default_runner = default_runner
