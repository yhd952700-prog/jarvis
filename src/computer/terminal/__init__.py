"""JARVIS Terminal 唯一权威（Computer 职责域，backend-five 第三批分片 A）。

Hermes terminal_backends 本地面 + approval/detection 纯算法直移植/适配
（MIT，Copyright (c) 2025 Nous Research，登记见
src/integrations/hermes/SBOM-hermes.json）。旧双面
src/ai/desktop_control/terminal.py 与 src/automation/shell.py 已删除，
调用方全部改走本包。云 terminal（daytona/modal/vercel）、docker/ssh
远程面、sudo 密码注入、cua-driver 不启用（启用须 Hughes 裁定）。
位置理由：src/computer/terminal 是 Computer 执行域权威；
src/integrations/hermes 只是 SBOM/notices 登记面（二批 runtime 移植
亦落执行域 src/ai 而非 integrations），二选一取执行域。
"""
from src.computer.terminal.config import (
    APPROVAL_KIND, ENV_VAR, MAX_OUTPUT_BYTES, MAX_TIMEOUT_SECONDS,
    SHELL_ENV, TerminalConfig, is_shell_enabled, terminal_enabled,
)
from src.computer.terminal.credential_files import (
    clear_credential_files, credential_files_for, register_credential_file,
)
from src.computer.terminal.gate import ShellDecision, describe_shell, evaluate_shell
from src.computer.terminal.local import LocalEnvironment, cap_output, default_runner
from src.computer.terminal.risk import (
    CommandAssessment, assess_command, tier_requires_approval,
)
from src.computer.terminal.service import (
    BotTerminalService, TerminalBlockedError, TerminalDisabledError,
    TerminalSessionNotFoundError, get_default_terminal_service,
    reset_default_terminal_service,
)

__all__ = [
    "APPROVAL_KIND", "ENV_VAR", "MAX_OUTPUT_BYTES", "MAX_TIMEOUT_SECONDS",
    "SHELL_ENV", "BotTerminalService", "CommandAssessment",
    "LocalEnvironment", "ShellDecision", "TerminalBlockedError",
    "TerminalConfig", "TerminalDisabledError",
    "TerminalSessionNotFoundError", "assess_command", "cap_output", "clear_credential_files",
    "credential_files_for", "register_credential_file",
    "default_runner", "describe_shell", "evaluate_shell",
    "get_default_terminal_service", "is_shell_enabled",
    "reset_default_terminal_service", "terminal_enabled",
    "tier_requires_approval",
]
