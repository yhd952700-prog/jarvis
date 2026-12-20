"""Desktop platform flags sole authority (backend-five16).

The Windows ``CREATE_NO_WINDOW`` creation flag was copied verbatim in
about / firewall / service / desktop_shortcut. One implementation;
callers keep the ``_no_window_flags`` name as an alias.
"""

from __future__ import annotations

import os
import subprocess


def no_window_flags() -> int:
    """Windows 下运行子进程时避免闪出控制台窗口；非 Windows 为 0。"""
    return getattr(subprocess, "CREATE_NO_WINDOW", 0) if os.name == "nt" else 0
