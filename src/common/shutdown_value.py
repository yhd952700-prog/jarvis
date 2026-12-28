"""Shutdown judgement sole authority (shutdown-check 2026-12-27).

Residual shutdown surfaces took tampered/stored shapes straight
into halting: a plugin auto-start stop crashed on a garbage
timeout or tampered thread handle (and a string timeout was
honoured), a network bus crashed on a garbage adapter registry
and logged adapter close errors verbatim, the desktop runner
accepted garbage host/port into uvicorn and crashed its stdin
watch on a garbage server handle, the lifecycle manager reported
``stopped`` without closing anything (even for a garbage
application), and one garbage browser session blocked closing
every other session. Garbage now fails closed: it halts nothing
extra, never proves stopped, never echoes.
"""
from __future__ import annotations
from .enum_value import enum_raw_or_none

import re
import threading
from typing import Any, List, Optional, Tuple

__all__ = [
    "adapter_items",
    "app_path_or_none",
    "close_callable_or_none",
    "host_or_none",
    "label_or_unknown",
    "port_or_none",
    "registry_values",
    "thread_or_none",
]

_HOST_RE = re.compile(r"^[A-Za-z0-9._:\-\[\]]{1,255}$")
_APP_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_.]*:[A-Za-z_][A-Za-z0-9_]*$")
_GARBAGE_TYPES = (dict, list, tuple, set, str, bytes, int, float, bool)


def thread_or_none(value: Any) -> Optional[threading.Thread]:
    return value if isinstance(value, threading.Thread) else None


def close_callable_or_none(obj: Any):
    """Bound ``close`` callable only; garbage handle reads None."""
    if obj is None or isinstance(obj, _GARBAGE_TYPES):
        return None
    close = getattr(obj, "close", None)
    return close if callable(close) else None


def label_or_unknown(value: Any) -> str:
    """Bounded enum/text label for logs; garbage reads 'unknown'.

    Never reprs the value: a tampered registry key must not ride
    into shutdown logs.
    """
    raw = enum_raw_or_none(value)
    if type(raw) is str and raw and len(raw) <= 64 \
            and all(32 <= ord(ch) < 127 for ch in raw):
        return raw
    return "unknown"


def adapter_items(value: Any) -> List[Tuple[str, Any]]:
    """(label, adapter) rows from a true dict registry; garbage empty."""
    if not isinstance(value, dict):
        return []
    return [(label_or_unknown(key), adapter)
            for key, adapter in list(value.items())[:1024]]


def registry_values(value: Any) -> list:
    """Values of a true dict registry; garbage empty, capped."""
    if not isinstance(value, dict):
        return []
    return list(value.values())[:4096]


def host_or_none(value: Any) -> Optional[str]:
    if not isinstance(value, str):
        return None
    host = value.strip()
    if not host or host != value or not _HOST_RE.match(host):
        return None
    return host


def port_or_none(value: Any) -> Optional[int]:
    if isinstance(value, bool) or not isinstance(value, int):
        return None
    return value if 1 <= value <= 65535 else None


def app_path_or_none(value: Any) -> Optional[str]:
    if not isinstance(value, str) or len(value) > 255:
        return None
    return value if _APP_RE.match(value) else None
