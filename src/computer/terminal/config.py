"""Terminal 配置（适配 Hermes terminal_backends/config.py 的本地面）。

云后端（daytona/modal/vercel）、docker/ssh 远程面不在本权威内启用：
配置里没有它们的开关，传了也拒绝（fail-closed），启用须 Hughes 裁定。
"""
from __future__ import annotations
from src.common.policy_value import TRUTHY_WORDS

import os
from dataclasses import dataclass

ENV_VAR = "JARVIS_BOT_TERMINAL_ENABLED"
SHELL_ENV = "JARVIS_AUTOMATION_SHELL_ENABLED"
APPROVAL_KIND = "bot_terminal"
MAX_TIMEOUT_SECONDS = 30.0
DEFAULT_TIMEOUT_SECONDS = 15.0
MAX_OUTPUT_BYTES = 65536
MAX_COMMAND_CHARS = 2000
MAX_ACTIVE_SESSIONS_PER_BOT = 4
MAX_HISTORY_ENTRIES = 50
_TRUE_VALUES = TRUTHY_WORDS
LOCAL_BACKEND = "local"


def _flag(name: str, env=None) -> bool:
    source = os.environ if env is None else env
    # Exact mapping/str only: an evil str strip()/lower() hook
    # opened the channel on a "false" value (terminal-check-f).
    if type(source) is not dict and source is not os.environ:
        return False
    raw = source.get(name, "")
    return type(raw) is str and raw.strip(" \t").lower() in _TRUE_VALUES


def terminal_enabled(env=None) -> bool:
    """Per-bot 终端 flag，默认关（本机桌面控制默认关、逐 Space 开的下层闸）。"""
    return _flag(ENV_VAR, env)


def is_shell_enabled(env=None) -> bool:
    """Owner shell 通道 flag，默认关。"""
    return _flag(SHELL_ENV, env)


@dataclass(frozen=True)
class TerminalConfig:
    backend: str = LOCAL_BACKEND
    max_timeout_seconds: float = MAX_TIMEOUT_SECONDS
    max_output_bytes: int = MAX_OUTPUT_BYTES

    def __post_init__(self):
        # Exact str only: an evil-eq backend posed as local while
        # carrying a cloud/docker spelling (terminal-check-f).
        if type(self.backend) is not str \
                or self.backend != LOCAL_BACKEND:
            raise ValueError(
                "terminal backend not enabled "
                "(cloud/docker/ssh backends require a separate ruling)")
        from src.common.terminal_value import (
            config_output_bytes_or_none, config_timeout_or_none)

        timeout = config_timeout_or_none(self.max_timeout_seconds)
        output = config_output_bytes_or_none(self.max_output_bytes)
        if timeout is None or output is None:
            raise ValueError("terminal config limits invalid")
        object.__setattr__(self, "max_timeout_seconds", timeout)
        object.__setattr__(self, "max_output_bytes", output)
