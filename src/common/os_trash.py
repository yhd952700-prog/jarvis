"""OS trash move via send2trash (BSD-3-Clause).

Single exit point: moving a file/folder to the operating system
trash/recycle bin (recoverable delete) delegates to the mature
``send2trash`` library (BSD-3-Clause, Copyright (c) 2017 Virgil
Dupras) instead of hand-written per-OS trash protocols or
irreversible unlink. Verified by real install/run 2026-12-29
(2.2.0, isolated venv + isolated HOME: Chinese-named file and
folder really moved into Trash/files with .trashinfo records).
Shape judgement stays with ``trash_value``; this module only
performs the OS move. Fail-closed: missing library, garbage
path, missing target, or filesystem root -> False, never a
fabricated success and never a hard delete fallback.
"""
from __future__ import annotations

import importlib.metadata
import importlib.util
import os
from pathlib import Path
from typing import Any, Dict


def send_to_trash(path: object) -> bool:
    """Move ``path`` to the OS trash; True only when it really moved."""
    if type(path) is str:
        text = path
    elif isinstance(path, os.PathLike) and not isinstance(path, str):
        try:
            text = os.fspath(path)
        except Exception:
            return False
        if type(text) is not str:
            return False
    else:
        return False
    if not text.strip():
        return False
    target = Path(text)
    try:
        resolved = target.resolve()
    except Exception:
        return False
    if resolved.parent == resolved:  # filesystem root
        return False
    if not target.exists() and not target.is_symlink():
        return False
    try:
        from send2trash import send2trash

        # send2trash's freedesktop backend binds HOMETRASH from
        # HOME/XDG_DATA_HOME at import time; a long-lived process
        # (or a test that isolates HOME after an earlier import)
        # would move files into the previous home's trash.
        # Refresh it from the current environment at call time.
        try:
            from send2trash import plat_other

            xdg = os.environ.get("XDG_DATA_HOME")
            base = xdg if xdg else str(
                Path.home() / ".local" / "share")
            # plat_other actually reads the bytes pair
            # XDG_DATA_HOME / HOMETRASH_B (bound at import);
            # refreshing only the str HOMETRASH left the move
            # going to the import-time home's trash.
            plat_other.XDG_DATA_HOME = os.fsencode(base)
            plat_other.HOMETRASH_B = os.path.join(
                os.fsencode(base), b"Trash")
            plat_other.HOMETRASH = os.path.join(base, "Trash")
        except Exception:
            pass
        send2trash(str(target))
    except Exception:
        return False
    return not target.exists()


def os_trash_status() -> Dict[str, Any]:
    """Trash backend status only; never moves/deletes any file.

    Honest availability: library absent reads available=False with
    version None, never a fabricated success (wiring76 entry).
    """
    if importlib.util.find_spec("send2trash") is None:
        return {"engine": "send2trash", "available": False,
                "version": None}
    try:
        version = importlib.metadata.version("send2trash")
    except importlib.metadata.PackageNotFoundError:
        version = None
    return {"engine": "send2trash", "available": True,
            "version": version}
