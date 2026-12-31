"""Orca status single exit (Hughes 2026-12-30 batch 15).

Orca (stablyai/orca, MIT, 225,831 stars read 2026-12-30;
whole-machine agent development environment running a fleet
of coding agents in parallel worktrees on desktop, mobile and
remote runtime, Linux AppImage about 352MB / deb about 264MB
at v1.4.328) is a whole-machine opponent: learn design and
extract parts only, never take it whole, or it becomes a
second agent authority beside Jarvis. Pinned dev preset only:
not bundled, installed or redistributed. This exit only
reports status: it never imports, installs or runs Orca,
never starts its fleet or remote runtime, and never echoes
credentials. Any run needs Hughes approval first.
"""
from __future__ import annotations

import shutil
from typing import Any, Dict

__all__ = ["orca_status"]


def orca_status() -> Dict[str, Any]:
    # Presence probe only; the agent fleet is never executed.
    present = shutil.which("orca") is not None
    return {
        "provider": "orca",
        "licence": "MIT",
        "installed": present,
        "installed_version": None,
        "bundled": False,
        "runs_agent": False,
        "second_authority": False,
        "approval_required": True,
        "note": "status only; whole-machine opponent preset, "
                "not bundled or installed (own ADE fleet/"
                "desktop/mobile/remote runtime would be a "
                "second authority, Linux AppImage about "
                "352MB), learn design and extract parts "
                "only, any run needs Hughes approval",
    }
