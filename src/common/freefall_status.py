"""freefall status single exit (Hughes 2026-12-30 batch 10).

freefall (walidboulanouar/freefall, MIT, about 47,702 stars
read 2026-12-30 batch6; Python brain loop.py 748,231 bytes
plus gate.py 348,940 bytes) is a whole-machine desktop
voice/screen agent. Taking it whole would install a second
desktop-agent authority beside Jarvis, and upstream carried
6 security advisories dated 2026-12-26, so it is a pinned
dev preset only: not bundled, installed or redistributed.
This exit only reports status: it never imports, installs
or runs freefall, never controls the desktop, and never
echoes credentials. Any run needs Hughes approval first
and a fresh advisory re-check.
"""
from __future__ import annotations

import shutil
from typing import Any, Dict

__all__ = ["freefall_status"]


def freefall_status() -> Dict[str, Any]:
    # Presence probe only; the agent is never executed.
    present = shutil.which("freefall") is not None
    return {
        "provider": "freefall",
        "licence": "MIT",
        "installed": present,
        "installed_version": None,
        "bundled": False,
        "runs_desktop_agent": False,
        "second_authority": False,
        "security_advisories": 6,
        "approval_required": True,
        "note": "status only; dev-time desktop-agent preset, "
                "not bundled or installed (whole-machine "
                "agent would be a second authority, upstream "
                "6 security advisories 2026-12-26), any run "
                "needs Hughes approval and advisory re-check",
    }
