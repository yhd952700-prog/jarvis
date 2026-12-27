"""Launch-shape judgement: one authority for 拉起 (launcher) surfaces.

scripts/launch_installed.py and scripts/start_jarvis.py read argv/env
ports, spawn commands and wait timeouts that may be garbage. Before
this, --api-port 0/-1/99999 rode through as a real port, int(True)
read port 1, a string port crashed _port_in_use, NaN/inf wait
timeouts faked instant failure or hung forever, and a bare-string
spawn command would iterate characters. Judgement is fail-closed:
garbage ports fall back to the default, garbage timeouts to a bounded
default, garbage commands never spawn.
"""
from __future__ import annotations

import math
from pathlib import Path
from typing import Any, Optional

DEFAULT_PORT = 8080


def judged_port(value: Any, default: int = DEFAULT_PORT) -> int:
    """True int port in [1,65535] (digit text accepted), else default."""
    if isinstance(value, bool):
        return default
    if isinstance(value, int):
        return value if 1 <= value <= 65535 else default
    if isinstance(value, str):
        text = value.strip()
        if text.isdigit():
            port = int(text)
            return port if 1 <= port <= 65535 else default
    return default


def judged_wait_timeout(value: Any, default: float = 60.0) -> float:
    """Finite positive timeout capped at 3600s, else default."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return default
    timeout = float(value)
    if not math.isfinite(timeout) or timeout <= 0:
        return default
    return min(timeout, 3600.0)


def judged_command(value: Any) -> Optional[list]:
    """Non-empty list/tuple of bounded clean text args, else None."""
    if not isinstance(value, (list, tuple)) or not value:
        return None
    out = []
    for item in value:
        if not isinstance(item, str) or not item or len(item) > 4096:
            return None
        if any(ord(ch) < 32 or ord(ch) == 127 for ch in item):
            return None
        out.append(item)
    return out


def judged_cwd(value: Any) -> Optional[Path]:
    if isinstance(value, Path):
        return value
    if isinstance(value, str) and value.strip() and len(value) <= 4096:
        return Path(value)
    return None


def judged_env(value: Any) -> Optional[dict]:
    """None stays None (inherit); dict of text pairs cleaned, else None."""
    if value is None:
        return None
    if not isinstance(value, dict):
        return None
    out = {}
    for key, item in value.items():
        if isinstance(key, str) and key and isinstance(item, str):
            out[key] = item
    return out


def judged_elapsed(value: Any) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return 0.0
    elapsed = float(value)
    return elapsed if math.isfinite(elapsed) and elapsed >= 0 else 0.0
