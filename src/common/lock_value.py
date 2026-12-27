"""Lock shape judging — sole authority for lock names/paths/holders/pids.

Lock metadata is a hint, never a decision; garbage shapes must not ride
into lock file paths (traversal), holder JSON (secrets/NaN), user-facing
descriptions (repr/forged lines), or pid liveness (bool/float/huge).
Exact types only: evil str/dict/list subclasses carry hooks that crash
judging and echo secrets, so they are garbage, not text/mappings.
"""
from __future__ import annotations

import math
import re
from pathlib import Path
from typing import Any, Optional

_SEGMENT = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,127}$")
_SECRET_WORDS = (
    "apikey", "accesstoken", "refreshtoken", "authtoken", "token",
    "secret", "password", "passwd", "credential", "privatekey",
)


def _exact_str(value: Any) -> bool:
    return type(value) is str


def _exact_number(value: Any) -> bool:
    return type(value) in (int, float)


def lock_name_or_none(value: Any) -> Optional[str]:
    if not _exact_str(value) or not _SEGMENT.match(value):
        return None
    if value in (".", "..") or ".." in value:
        return None
    return value


def lock_subdir_or_none(value: Any) -> Optional[str]:
    if type(value) is str and value == "":
        return ""
    if not _exact_str(value) or value.startswith(("/", "\\")):
        return None
    parts = value.replace("\\", "/").split("/")
    if not parts or len(parts) > 8 or any(lock_name_or_none(p) is None for p in parts):
        return None
    return "/".join(parts)


def lock_root_or_none(value: Any) -> Optional[Path]:
    if isinstance(value, Path) and type(value).__module__ == "pathlib":
        # PosixPath/WindowsPath are Path subclasses; user subclasses
        # (evil __str__/__fspath__ hooks) are not.
        text = str(value)
    elif _exact_str(value):
        text = value
    else:
        return None
    if text.strip() and "\x00" not in text and len(text) <= 4096:
        return Path(text).expanduser()
    return None


def single_line_or_none(value: Any, limit: int = 500) -> Optional[str]:
    if not _exact_str(value):
        return None
    if type(limit) is not int or not 1 <= limit <= 100_000:
        limit = 500
    text = " ".join(value[:100_000].split())
    if not text:
        return None
    return text[:limit]


class _LockDrop:
    pass


_DROP = _LockDrop()


def _secret_key(key: str) -> bool:
    norm = re.sub(r"[^a-z0-9]", "", key.lower())
    return norm in _SECRET_WORDS or norm.endswith(
        ("token", "secret", "password", "passwd", "apikey", "credential", "privatekey")
    )


def _scrub(value: Any, depth: int, budget: list) -> Any:
    if budget[0] <= 0:
        return _DROP
    if type(value) is dict:
        if depth > 4:
            return _DROP
        out = {}
        for key, item in list(value.items())[:32]:
            if not _exact_str(key) or len(key) > 128 or _secret_key(key):
                continue
            cleaned = _scrub(item, depth + 1, budget)
            if cleaned is not _DROP:
                out[key] = cleaned
        return out
    if type(value) in (list, tuple):
        if depth > 4:
            return _DROP
        out = []
        for item in list(value)[:20]:
            cleaned = _scrub(item, depth + 1, budget)
            if cleaned is not _DROP:
                out.append(cleaned)
        return out
    if type(value) is float:
        return value if math.isfinite(value) else _DROP
    if type(value) is str:
        text = value[: min(512, budget[0])]
        budget[0] -= len(text)
        return text
    if type(value) is int:
        return value if abs(value) <= 10**18 else _DROP
    if type(value) is bool or value is None:
        return value
    return _DROP


def holder_or_empty(value: Any) -> dict:
    if type(value) is not dict:
        return {}
    cleaned = _scrub(value, 0, [4096])
    if type(cleaned) is not dict:
        return {}
    # pid/task identity fields only make sense as scalars; containers
    # there are garbage riding into audit/description surfaces.
    for key in ("pid", "task_id", "actor", "url", "started_at"):
        if key in cleaned and type(cleaned[key]) in (dict, list, tuple):
            del cleaned[key]
    return cleaned


def pid_or_none(value: Any) -> Optional[int]:
    if type(value) is str:
        text = value.strip()
        if not text.isdigit() or len(text) > 10:
            return None
        value = int(text)
    if type(value) is not int or not 1 <= value <= 2_147_483_647:
        return None
    return value


def timeout_ms_or_none(value: Any) -> Optional[float]:
    if not _exact_number(value):
        return None
    number = float(value)
    if not math.isfinite(number) or number <= 0 or number > 86_400_000:
        return None
    return number


def timeout_seconds_or_none(value: Any) -> Optional[float]:
    if not _exact_number(value):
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
    if _exact_str(value):
        items = [value]
    elif type(value) in (list, tuple):
        if len(value) > 64:
            return None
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
    """A real epoch reading: exact int/float, finite, >= 0.

    NaN/inf activity times silently disable an idle lock (idle
    arithmetic against them never exceeds the timeout), and container
    times crash float() on the auth path.
    """
    if not _exact_number(value):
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
    if type(value) is not int:
        return None
    if value == 0 or 60 <= value <= 28_800:
        return value
    return None


def idle_timeout_env_or_none(raw: Any) -> Optional[int]:
    """Env timeout raw integer: integer text only, >= 0 (caller clamps).

    Float text ("0.9", "1e3") and negatives are illegal (caller falls
    back), never truncated into a disabled lock.
    """
    if not _exact_str(raw):
        return None
    text = raw.strip()
    if not text.isdigit() or len(text) > 10:
        return None
    return int(text)
