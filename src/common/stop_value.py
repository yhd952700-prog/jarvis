"""Stop judgement sole authority (stop-check 2026-12-27).

Residual stop surfaces took caller/stored shapes straight into
process matching, port re-checks, team emergency-stop and thread
lifecycle: a container root crashed ``Path()`` (or rode as repr
into the result), garbage timeout crashed or hung the uninstall
wait, garbage psutil rows crashed matching mid-scan, a non-dict
instance file crashed the port re-check while ``port=true`` /
``99999`` read as real ports, garbage connections crashed the
still-listening proof, garbage team task rows crashed emergency
stop (container task ids rode as repr), and tampered tray/resident
stop state crashed shutdown. Garbage now fails closed: it stops
nothing extra, never proves stopped, and never echoes.
"""
from __future__ import annotations

import math
import threading
from pathlib import Path
from typing import Any, List, Optional

__all__ = [
    "cmdline_text",
    "pid_or_none",
    "port_or_none",
    "principal_or_default",
    "root_or_none",
    "stop_task_id_or_none",
    "stop_timeout",
    "task_rows",
]

_MAX_TEXT = 4096
_MAX_PID = 2**31 - 1


def root_or_none(value: Any) -> Optional[Path]:
    """Install root: real str/Path text only, else None."""
    if isinstance(value, Path):
        text = str(value)
    elif isinstance(value, str):
        text = value
    else:
        return None
    if not text.strip() or len(text) > _MAX_TEXT:
        return None
    if any(ord(ch) < 32 or ord(ch) == 127 for ch in text):
        return None
    return Path(text)


def stop_timeout(value: Any, default: float = 10.0) -> float:
    """Judged stop wait seconds in [0, 3600], else ``default``.

    Explicit 0 stays 0 (no grace wait, force immediately).
    """
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return default
    number = float(value)
    if not math.isfinite(number) or not 0 <= number <= 3600:
        return default
    return number


def pid_or_none(value: Any) -> Optional[int]:
    """True positive int pid only (bool/float/str/container: None)."""
    if isinstance(value, bool) or not isinstance(value, int):
        return None
    return value if 1 <= value <= _MAX_PID else None


def cmdline_text(value: Any) -> str:
    """Cmdline as text from a list/tuple of true strings only.

    A bare string is one garbage value, never a cmdline; non-text
    items are dropped, never repr-joined.
    """
    if not isinstance(value, (list, tuple)):
        return ""
    parts = [item for item in value[:256]
             if isinstance(item, str) and len(item) <= _MAX_TEXT]
    return " ".join(parts)


def port_or_none(value: Any) -> Optional[int]:
    """True TCP port int in [1, 65535] only."""
    if isinstance(value, bool) or not isinstance(value, int):
        return None
    return value if 1 <= value <= 65535 else None


def stop_task_id_or_none(value: Any) -> Optional[str]:
    """Team task id label: bounded single-token text only."""
    if not isinstance(value, str):
        return None
    if not value or len(value) > 256 or value != value.strip():
        return None
    if any(ord(ch) < 32 or ord(ch) == 127 for ch in value):
        return None
    return value


def task_rows(value: Any) -> List[dict]:
    """Judged task rows from a list/tuple; anything else is empty."""
    if not isinstance(value, (list, tuple)):
        return []
    return [row for row in value[:1000] if isinstance(row, dict)]


def principal_or_default(value: Any) -> str:
    """Audit principal label; garbage reads the neutral ``root``."""
    judged = stop_task_id_or_none(value)
    return judged if judged is not None else "root"


def stop_event_or_none(value: Any) -> Optional[threading.Event]:
    return value if isinstance(value, threading.Event) else None
