"""Lock shape judging — sole authority for lock names/paths/holders/pids.

Lock metadata is a hint, never a decision; garbage shapes must not ride
into lock file paths (traversal), holder JSON (secrets/NaN), user-facing
descriptions (repr/forged lines), or pid liveness (bool/float/huge).
"""
from __future__ import annotations

import math
import os
import re
from pathlib import Path
from typing import Any, Optional

from .memory_value import clean_context

_SEGMENT = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,127}$")


def lock_name_or_none(value: Any) -> Optional[str]:
    if not isinstance(value, str) or not _SEGMENT.match(value):
        return None
    if value in (".", "..") or ".." in value:
        return None
    return value


def lock_subdir_or_none(value: Any) -> Optional[str]:
    if value == "":
        return ""
    if not isinstance(value, str) or value.startswith(("/", "\\")):
        return None
    parts = value.replace("\\", "/").split("/")
    if not parts or any(lock_name_or_none(p) is None for p in parts):
        return None
    return "/".join(parts)


def lock_root_or_none(value: Any) -> Optional[Path]:
    if isinstance(value, (str, os.PathLike)):
        try:
            text = os.fspath(value)
        except TypeError:
            return None
        if isinstance(text, str) and text.strip() and "\x00" not in text:
            return Path(text).expanduser()
    return None


def single_line_or_none(value: Any, limit: int = 500) -> Optional[str]:
    if not isinstance(value, str):
        return None
    text = " ".join(value.split())
    if not text:
        return None
    return text[:limit]


def _scrub(value: Any) -> Any:
    if isinstance(value, dict):
        return {k: _scrub(v) for k, v in value.items()
                if _scrub(v) is not _DROP}
    if isinstance(value, (list, tuple)):
        return [v for v in (_scrub(i) for i in value) if v is not _DROP]
    if isinstance(value, float):
        return value if math.isfinite(value) else _DROP
    if isinstance(value, (str, int, bool)) or value is None:
        return value
    return _DROP


class _LockDrop:
    pass


_DROP = _LockDrop()


def holder_or_empty(value: Any) -> dict:
    if not isinstance(value, dict):
        return {}
    try:
        cleaned = clean_context(value)
    except ValueError:
        return {}
    # pid/task identity fields only make sense as scalars; containers
    # there are garbage riding into audit/description surfaces.
    for key in ("pid", "task_id", "actor", "url", "started_at"):
        if key in cleaned and isinstance(cleaned[key], (dict, list, tuple)):
            del cleaned[key]
    return _scrub(cleaned)


def pid_or_none(value: Any) -> Optional[int]:
    if isinstance(value, bool):
        return None
    if isinstance(value, str):
        text = value.strip()
        if not text.isdigit() or len(text) > 10:
            return None
        value = int(text)
    if not isinstance(value, int) or not 1 <= value <= 2_147_483_647:
        return None
    return value


def timeout_ms_or_none(value: Any) -> Optional[float]:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    number = float(value)
    if not math.isfinite(number) or number <= 0 or number > 86_400_000:
        return None
    return number


def timeout_seconds_or_none(value: Any) -> Optional[float]:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    number = float(value)
    if not math.isfinite(number) or number < 0 or number > 86_400:
        return None
    return number


def lock_key_or_none(value: Any) -> Optional[str]:
    return single_line_or_none(value, 256)


def node_addrs_or_none(value: Any) -> Optional[list]:
    if value is None:
        return []
    if isinstance(value, str):
        items = [value]
    elif isinstance(value, (list, tuple)):
        items = list(value)
    else:
        return None
    out = []
    for item in items:
        text = single_line_or_none(item, 256)
        if text is None:
            return None
        out.append(text)
    return out


def finite_time_or_none(value: Any) -> Optional[float]:
    """A real epoch reading: int/float, never bool, finite, >= 0.

    NaN/inf activity times silently disable an idle lock (idle
    arithmetic against them never exceeds the timeout), and container
    times crash float() on the auth path.
    """
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    number = float(value)
    if not math.isfinite(number) or number < 0:
        return None
    return number


def idle_timeout_int_or_none(value: Any) -> Optional[int]:
    """Strict idle-lock timeout seconds: real int, 0 or 60..28800.

    Floats/strings are refused rather than truncated — 60.9 -> 60 and
    "0.9" -> 0 (lock silently disabled) are shape lies.
    """
    if isinstance(value, bool) or not isinstance(value, int):
        return None
    if value == 0 or 60 <= value <= 28_800:
        return value
    return None


def idle_timeout_env_or_none(raw: Any) -> Optional[int]:
    """Env timeout raw integer: integer text only, >= 0 (caller clamps).

    Float text ("0.9", "1e3") and negatives are illegal (caller falls
    back), never truncated into a disabled lock.
    """
    if not isinstance(raw, str):
        return None
    text = raw.strip()
    if not text.isdigit() or len(text) > 10:
        return None
    return int(text)
