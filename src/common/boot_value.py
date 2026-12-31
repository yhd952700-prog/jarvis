"""Boot-shape judgement: one authority for autostart (开机自启) surfaces.

The HKCU Run registration reads caller/registry shapes that may be
garbage (tampered registry values of the wrong type, injected fakes,
stock bad rows). Before this, a bytes/list/dict command crashed or
faked the legacy ``--open-browser`` flag, a substring in a path read
as that flag, an empty root silently fell back to the repo root, a
garbage value name rode repr/secret into results, and — worst — a
broad root (``\\``, ``C:``, ``C:\\``) or a sibling prefix
(``C:\\Jarvis`` matching ``C:\\JarvisEvil``) deleted other apps'
Run values during uninstall cleanup. Judgement here is fail-closed:
garbage never registers, never deletes, never reads as enabled, and
never rides repr/secret into results or errors.
"""
from __future__ import annotations
from src.common.policy_value import CONCRETE_PATH_TYPE_NAMES

import os
import re
from pathlib import Path
from typing import Any, Optional

_OPEN_BROWSER_RE = re.compile(r"(?<![\w-])--open-browser(?![\w=.-])")
_DRIVE_RE = re.compile(r"^[A-Za-z]:[\\/]")


def _bounded_text(value: Any, cap: int) -> Optional[str]:
    if not isinstance(value, str):
        return None
    text = value.strip()
    if not text or len(text) > cap:
        return None
    if any(ord(ch) < 32 or ord(ch) == 127 for ch in text):
        return None
    return text


def judged_value_name(value: Any) -> Optional[str]:
    """Registry value name: bounded clean text, else None."""
    return _bounded_text(value, 255)


def judged_command(value: Any) -> Optional[str]:
    """Registered command: bounded clean text, else None.

    REG_BINARY (bytes) / REG_MULTI_SZ (list) values are garbage for a
    Run entry — they must not read as enabled or crash flag checks.
    """
    return _bounded_text(value, 8192)


def judged_root(value: Any) -> Optional[Path]:
    """Install root: real str/PathLike bounded clean text, else None."""
    if type(value) is str or (type(value).__module__ == "pathlib" and type(value).__name__ in CONCRETE_PATH_TYPE_NAMES):
        try:
            text = os.fspath(value)
        except (TypeError, ValueError):
            return None
        clean = _bounded_text(text, 1024)
        return Path(clean) if clean is not None else None
    return None


def open_browser_flag(value: Any) -> bool:
    """Legacy ``--open-browser`` as a whole flag token only."""
    command = judged_command(value)
    return bool(command and _OPEN_BROWSER_RE.search(command))


def _root_needle(value: Any) -> Optional[str]:
    """Normalised absolute root needle, or None if too broad/relative.

    Refuses drive roots (``C:\\``), bare separators, relative and
    single-component roots: matching those would delete other apps'
    Run values. Needs an absolute path with at least two components
    below the anchor (``C:\\Jarvis``, ``/home/user/jarvis``,
    ``\\\\server\\share\\jarvis``).
    """
    root = judged_root(value)
    if root is None:
        return None
    text = str(root).replace("/", "\\").rstrip("\\")
    if _DRIVE_RE.match(text + "\\"):
        parts = [p for p in text[2:].split("\\") if p and p != "."]
        if len(parts) < 1 or ".." in parts:
            return None
        return text.lower()
    if text.startswith("\\\\"):
        parts = [p for p in text[2:].split("\\") if p and p != "."]
        if len(parts) < 3 or ".." in parts:
            return None
        return text.lower()
    if text.startswith("\\"):
        # POSIX absolute root judged on a Windows surface: rebuild
        # with forward slashes and require two components.
        posix = str(root).rstrip("/")
        parts = [p for p in posix.split("/") if p and p != "."]
        if len(parts) < 2 or ".." in parts:
            return None
        return text.lower()
    return None


def command_points_to_root(command: Any, root: Any) -> bool:
    """True only if the command references the root at a path boundary.

    ``C:\\Jarvis\\app.exe`` points to ``C:\\Jarvis``;
    ``C:\\JarvisEvil\\app.exe`` does not.
    """
    needle = _root_needle(root)
    text = judged_command(command)
    if needle is None or text is None:
        return False
    haystack = text.replace("/", "\\").lower()
    start = 0
    while True:
        idx = haystack.find(needle, start)
        if idx < 0:
            return False
        after = haystack[idx + len(needle):idx + len(needle) + 1]
        if after in ("", "\\", '"', "'", " ", "\t"):
            return True
        start = idx + 1
