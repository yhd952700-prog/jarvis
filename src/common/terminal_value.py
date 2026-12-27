"""Terminal execution shape judgement (terminal check 2026-12-26).

Single authority for what may shape a terminal action beyond the
session face (``session_value`` owns session/bot/space identity,
secret names and session timeouts; this module delegates to it).

Before this, each terminal face str()-ified or bool()-read its
own inputs: ``evaluate_shell(shell_enabled="false",
is_owner="false")`` opened the owner shell, an unknown risk
string read as no-approval-needed, a bare-string argv executed
character by character, a NaN timeout crashed ``communicate``
after spawn leaving the child unkilled, list space/bot ids
became repr workspaces and registry owners, and garbage env
values rode into ``Popen``.  Write faces refuse (None / caller
raises); read faces clean garbage to empty/unknown and never
match a real space, process or approval.
"""
from __future__ import annotations

import math
import re
from pathlib import Path
from typing import Any, Dict, List, Optional

from .session_value import session_id_or_none, session_timeout_or_none

MAX_ARGV_ITEMS = 256
MAX_ARGV_ITEM_CHARS = 32768
MAX_ARGV_TOTAL_CHARS = 131072
MAX_ENV_ENTRIES = 512
MAX_ENV_VALUE_CHARS = 262144
MAX_PASSTHROUGH_NAMES = 256
ENV_NAME_MAX_CHARS = 128

_ENV_NAME_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")
RISKS = ("safe", "dangerous", "sensitive", "hardline")
APPROVAL_TIERS = ("ask_first", "run_all", "never_ask", "purchase_always")


def true_flag(value: Any) -> bool:
    """Only a real JSON True opens a terminal gate."""
    return value is True


def terminal_id_or_none(value: Any) -> Optional[str]:
    return session_id_or_none(value)


def optional_terminal_id(value: Any) -> Optional[str]:
    """Optional bot/session id: blank reads ``""``, garbage None."""
    if value is None or value == "":
        return ""
    return session_id_or_none(value)


def argv_or_none(value: Any) -> Optional[List[str]]:
    """Bounded argv list of plain strings, or None.

    A bare string is refused, never split into characters (or
    shell-split: execution is argv-only by design).
    """
    if not isinstance(value, (list, tuple)):
        return None
    if not value or len(value) > MAX_ARGV_ITEMS:
        return None
    argv: List[str] = []
    total = 0
    for item in value:
        if not isinstance(item, str) or "\x00" in item \
                or len(item) > MAX_ARGV_ITEM_CHARS:
            return None
        total += len(item)
        if total > MAX_ARGV_TOTAL_CHARS:
            return None
        argv.append(item)
    if not argv[0].strip():
        return None
    return argv


def terminal_timeout_or_none(value: Any, *, default: float,
                             low: float, high: float) -> Optional[float]:
    return session_timeout_or_none(value, default=default, low=low, high=high)


def config_timeout_or_none(value: Any) -> Optional[float]:
    """Configured ceiling: strict finite, clamped [1, 3600]."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    number = float(value)
    if not math.isfinite(number) or number <= 0:
        return None
    return min(max(number, 1.0), 3600.0)


def config_output_bytes_or_none(value: Any) -> Optional[int]:
    if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
        return None
    return min(value, 16 * 1024 * 1024)


def env_name_or_none(value: Any) -> Optional[str]:
    if not isinstance(value, str):
        return None
    name = value.strip()
    if not name or len(name) > ENV_NAME_MAX_CHARS \
            or not _ENV_NAME_RE.match(name):
        return None
    return name


def env_value_or_none(value: Any) -> Optional[str]:
    if not isinstance(value, str) or "\x00" in value \
            or len(value) > MAX_ENV_VALUE_CHARS:
        return None
    return value


def env_map_clean(value: Any) -> Dict[str, str]:
    """Read-face env cleaning: garbage entries dropped, never repr."""
    if not isinstance(value, dict):
        return {}
    env: Dict[str, str] = {}
    for raw_name, raw_value in list(value.items())[:MAX_ENV_ENTRIES]:
        name = env_name_or_none(raw_name)
        judged = env_value_or_none(raw_value)
        if name is not None and judged is not None:
            env[name] = judged
    return env


def env_map_or_none(value: Any) -> Optional[Dict[str, str]]:
    """Write-face env (vault injection): any garbage refuses."""
    if value is None:
        return {}
    if not isinstance(value, dict) or len(value) > MAX_ENV_ENTRIES:
        return None
    env: Dict[str, str] = {}
    for raw_name, raw_value in value.items():
        name = env_name_or_none(raw_name)
        judged = env_value_or_none(raw_value)
        if name is None or judged is None:
            return None
        env[name] = judged
    return env


def output_bytes_or_none(value: Any) -> Optional[bytes]:
    if isinstance(value, (bytes, bytearray, memoryview)):
        return bytes(value)
    return None


def pid_or_none(value: Any) -> Optional[int]:
    if isinstance(value, bool) or not isinstance(value, int):
        return None
    return value if 1 <= value <= 2 ** 31 - 1 else None


def grace_seconds(value: Any, default: float = 2.0) -> float:
    """Termination grace: strict finite clamped [0.1, 30]."""
    judged = session_timeout_or_none(value, default=default,
                                     low=0.1, high=30.0)
    return float(default) if judged is None else judged


def risk_or_unknown(value: Any) -> str:
    if not isinstance(value, str):
        return "unknown"
    risk = value.strip().lower()
    return risk if risk in RISKS else "unknown"


def tier_or_default(value: Any) -> str:
    if isinstance(value, str) and value.strip().lower() in APPROVAL_TIERS:
        return value.strip().lower()
    return "ask_first"


def command_text_or_none(value: Any, max_chars: int = 100_000) -> Optional[str]:
    if not isinstance(value, str) or len(value) > max_chars \
            or "\x00" in value:
        return None
    try:
        value.encode("utf-8")
    except UnicodeEncodeError:  # lone surrogates can never reach a shell
        return None
    return value


def path_or_none(value: Any) -> Optional[Path]:
    """Workspace/root path: str/Path only, never a repr directory."""
    if isinstance(value, Path):
        return value
    if isinstance(value, str) and value.strip() and "\x00" not in value:
        return Path(value.strip()).expanduser()
    return None


def relative_path_or_none(value: Any) -> Optional[str]:
    if not isinstance(value, str):
        return None
    rel = value.strip()
    if not rel or rel == "." or len(rel) > 1024 or "\x00" in rel:
        return None
    parts = Path(rel).parts
    if Path(rel).is_absolute() or ".." in parts or not parts:
        return None
    return rel
