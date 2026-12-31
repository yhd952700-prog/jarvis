"""T3 Code status single exit (Hughes 2026-12-30 batch 16).

T3 Code (pingdotgg/t3code, MIT, about 118k stars read
2026-12-30; whole-machine control plane that runs coding
agents on your machine from desktop, web and phone clients)
is a whole-machine opponent: learn design and extract parts
only, never take it whole, or it becomes a second agent
control authority beside Jarvis. Pinned dev preset only: not
bundled, installed or redistributed. This exit only reports
status: it never imports, installs or runs T3 Code, never
starts its server or drives any coding agent, and never
echoes credentials. Any run needs Hughes approval first.
"""
from __future__ import annotations

import shutil
from typing import Any, Dict

__all__ = ["t3code_status"]


def t3code_status() -> Dict[str, Any]:
    # Presence probe only; the control plane is never executed.
    present = shutil.which("t3") is not None
    return {
        "provider": "t3code",
        "licence": "MIT",
        "installed": present,
        "installed_version": None,
        "bundled": False,
        "runs_agent": False,
        "second_authority": False,
        "approval_required": True,
        "note": "status only; whole-machine opponent preset, "
                "not bundled or installed (its control plane "
                "would be a second authority), learn design "
                "and extract parts only, any run needs "
                "Hughes approval",
    }
