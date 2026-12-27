"""Computer 后端唯一权威工厂（第四批分片C）。

后端只有三件：WindowsComputerBackend（真机，native）、
BrowserComputerBackend（唯一浏览器引擎适配器）、
FakeComputerBackend（仅测试注入）。生产选择绝不落到 fake：
kind=fake 无显式 allow_fake=True 即拒绝；非 win32 默认桌面后端
直接不可用（fail-closed），不静默降级假画面。本机桌面默认关、
逐 Space 开由 lease/gate 守，本工厂不改该口径；云 terminal /
云电脑不启用（无此 kind）。
"""
from __future__ import annotations

import sys
from typing import Any, Tuple

from ...common.computer_value import flag_or_false, label_or_empty
from .agent_desktop import AgentDesktopBackend, find_agent_desktop_binary
from .browser import BrowserComputerBackend
from .fake import FakeComputerBackend
from .windows import ALLOWED_ACTIONS, ALLOWED_APPS, WindowsComputerBackend


class ComputerBackendUnavailable(RuntimeError):
    """请求的后端不可用/不许用（如实失败，不降级 fake）。"""


def create_computer_backend(kind: Any = None, *,
                            allow_fake: bool = False) -> Any:
    """按 kind 创建后端。fake 仅 allow_fake=True（测试注入）可达。"""
    raw = label_or_empty(getattr(kind, "value", kind), 64).lower()
    if raw == "native":
        # agent-desktop 在位优先（语义树引擎）；不在位回退旧 windows 面，
        # 真机等价验证后删旧。非 win32 无引擎如实不可用，不降级 fake。
        if find_agent_desktop_binary():
            return AgentDesktopBackend()
        if sys.platform == "win32":
            return WindowsComputerBackend()
        raise ComputerBackendUnavailable(
            "native desktop engine unavailable: agent-desktop binary "
            f"absent and host is {sys.platform} (no fake fallback)")
    if raw == "fake":
        if not flag_or_false(allow_fake):
            raise ComputerBackendUnavailable(
                "fake backend is test-injection only; production "
                "selection must use the real native backend")
        return FakeComputerBackend()
    # Never echo the requested kind: garbage may carry secrets.
    raise ComputerBackendUnavailable(
        "computer backend is not available "
        "(only native; fake is test-injection only)")


def default_desktop_backends() -> Tuple[Any, Any]:
    """DesktopSessionService 默认后端：win32 真机，其余 fail-closed。"""
    if find_agent_desktop_binary():
        return AgentDesktopBackend(), BrowserComputerBackend(headless=False)
    if sys.platform != "win32":
        raise ComputerBackendUnavailable(
            "local desktop control requires agent-desktop or the Windows "
            f"backend; this host is {sys.platform} (no fake fallback)")
    return WindowsComputerBackend(), BrowserComputerBackend(headless=False)


__all__ = [
    "ALLOWED_ACTIONS", "ALLOWED_APPS", "AgentDesktopBackend",
    "BrowserComputerBackend",
    "ComputerBackendUnavailable", "FakeComputerBackend",
    "WindowsComputerBackend", "create_computer_backend",
    "default_desktop_backends",
]
