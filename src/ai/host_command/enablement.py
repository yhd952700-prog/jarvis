"""U1 — future enablement gate (default OFF / DENY).

Mirrors the kernel enforcement control point (``JARVIS_KERNEL_POLICY_ENFORCE``):
a single, reversible, deployment-side switch. With it unset the host-command
subsystem is inert (the broker denies everything). Flipping it ON later is a
config/policy change, NOT a rebuild -- and even when ON, the capability model
stays default-DENY, so nothing executes until explicit capabilities are granted.

This module deliberately does NOT decide *whether* host-command should ever be
enabled; that is a sovereign decision. It only provides the safe, default-off
switch and a cache + ``reload()`` so config changes take effect without restart.
"""

from __future__ import annotations

import os
from typing import Optional

from src.common.shell_value import enablement_echo, enablement_flag
from src.common.singleton import ReloadableCache

#: Environment variable controlling whether host-command execution is armed.
ENV_VAR = "JARVIS_HOST_COMMAND_ENABLED"

_cache: ReloadableCache[bool] = ReloadableCache()
reload = _cache.reload


def parse_enablement(spec: Optional[str]) -> bool:
    """True only for an explicit opt-in value; everything else (incl. unset) is OFF.

    Delegates to the shell_value authority (host-check-d):
    exact bounded text only, subclass hooks never run.
    """
    return enablement_flag(spec)


def full_authority() -> bool:
    """完全授权模式下主机命令一并放开（老板 2026-11-11 的决定）。

    读取失败一律当作非全权：这是放宽方向的开关，失败必须更严。
    """
    try:
        from src.security.authority_mode import is_full

        return is_full() is True
    except Exception:  # pragma: no cover - 权限模块不可用时保持默认 DENY
        return False


#: 旧名别名（broker 等既有导入点保留原名，指向同一权威）。
_full_authority = full_authority


def is_enabled() -> bool:
    """Whether host-command execution is currently armed.

    两个来源任一成立即为真：显式环境变量 ``JARVIS_HOST_COMMAND_ENABLED``，或
    处于完全授权模式。后者**不改变**能力/审批管线的其余闸门 —— 全权模式下仍有
    提权拒绝、危险命令一次确认、敏感路径拦截。
    """
    spec = os.environ.get(ENV_VAR, "")
    full = full_authority()
    return _cache.get((spec, full), lambda: parse_enablement(spec) or full)


def describe() -> dict:
    """Operational snapshot of the enablement configuration (audit/dashboard)."""
    return {
        "env_var": ENV_VAR,
        # Known spellings only (host-check-d): raw env text
        # (unbounded, possibly secret-shaped) never echoes.
        "spec": enablement_echo(os.environ.get(ENV_VAR, "")),
        "enabled": is_enabled(),
        "authority_mode_full": full_authority(),
    }
