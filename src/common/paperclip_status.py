"""Paperclip status single exit (Hughes 2026-12-30 batch 18).

Paperclip (paperclipai/paperclip, MIT, 125720 stars and
719567 KB repo read 2026-12-30; whole-machine app to manage
agents at work) is a whole-machine opponent: learn design
and extract parts only, never take it whole, or it becomes
a second agent management authority beside Jarvis. Pinned
dev preset only: not bundled, installed or redistributed.
This exit only reports status: it never imports, installs
or runs Paperclip, never starts its server or manages any
agent, and never echoes credentials. Any run needs Hughes
approval first.
"""
from __future__ import annotations

import shutil
from typing import Any, Dict

__all__ = ["paperclip_status"]


def paperclip_status() -> Dict[str, Any]:
    # Presence probe only; the app is never executed.
    present = shutil.which("paperclip") is not None
    return {
        "provider": "paperclip",
        "licence": "MIT",
        "installed": present,
        "installed_version": None,
        "bundled": False,
        "runs_agent": False,
        "second_authority": False,
        "approval_required": True,
        "note": "status only; whole-machine opponent preset, "
                "not bundled or installed (its agent "
                "management would be a second authority), "
                "learn design and extract parts only, any "
                "run needs Hughes approval",
    }
