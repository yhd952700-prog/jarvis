"""Rakazo status single exit (Hughes 2026-12-30 batch 19).

Rakazo (elie222/rakazo, Apache-2.0, 12,879 stars and about
452MB repository read 2026-12-30; whole-machine open-source
Grok Bot alternative with its own bots, chosen model and
sandbox workspace) is a whole-machine opponent: learn design
and extract parts only, never take it whole, or it becomes a
second agent authority beside Jarvis. Pinned dev preset only:
not bundled, installed or redistributed. This exit only
reports status: it never imports, installs or runs Rakazo,
never starts its bots or sandbox, and never echoes
credentials. Any run needs Hughes approval first.
"""
from __future__ import annotations

import shutil
from typing import Any, Dict

__all__ = ["rakazo_status"]


def rakazo_status() -> Dict[str, Any]:
    # Presence probe only; the agent is never executed.
    present = shutil.which("rakazo") is not None
    return {
        "provider": "rakazo",
        "licence": "Apache-2.0",
        "installed": present,
        "installed_version": None,
        "bundled": False,
        "runs_agent": False,
        "second_authority": False,
        "approval_required": True,
        "note": "status only; whole-machine opponent preset, "
                "not bundled or installed (own bots/model/"
                "sandbox workspace would be a second "
                "authority, repository about 452MB), learn "
                "design and extract parts only, any run "
                "needs Hughes approval",
    }
