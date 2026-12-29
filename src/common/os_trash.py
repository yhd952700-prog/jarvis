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

import os
from pathlib import Path


def send_to_trash(path: object) -> bool:
    """Move ``path`` to the OS trash; True only when it really moved."""
    if isinstance(path, bool) or not isinstance(path, (str, os.PathLike)):
        return False
    text = os.fspath(path)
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

        send2trash(str(target))
    except Exception:
        return False
    return not target.exists()
