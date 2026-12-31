"""OpenCode status single exit (Hughes 2026-12-30 batch 13).

OpenCode (anomalyco/opencode, MIT, about 237k stars read
2026-12-30; whole-machine coding agent with its own TUI,
desktop app and server, npm package about 216MB including
the platform binary) is a whole-machine opponent: learn
design and extract parts only, never take it whole, or it
becomes a second agent authority beside Jarvis. Pinned dev
preset only: not bundled, installed or redistributed. This
exit only reports status: it never imports, installs or
runs OpenCode, never starts its server, and never echoes
credentials. Any run needs Hughes approval first.
"""
from __future__ import annotations

import shutil
from typing import Any, Dict

__all__ = ["opencode_status"]


def opencode_status() -> Dict[str, Any]:
    # Presence probe only; the agent is never executed.
    present = shutil.which("opencode") is not None
    return {
        "provider": "opencode",
        "licence": "MIT",
        "installed": present,
        "installed_version": None,
        "bundled": False,
        "runs_agent": False,
        "second_authority": False,
        "approval_required": True,
        "note": "status only; whole-machine opponent preset, "
                "not bundled or installed (own TUI/desktop/"
                "server would be a second authority, npm "
                "package about 216MB), learn design and "
                "extract parts only, any run needs Hughes "
                "approval",
    }
