"""OpenMausBot status single exit (Hughes 2026-12-30 batch 20).

OpenMausBot (milind-soni/OpenMausBot, Apache-2.0 core,
33,688 stars and about 1.28GB repository read 2026-12-30;
whole-machine open-source Grok Bot alternative where each
bot has its own model, connected apps and virtual machine;
its enterprise/ directory is under a separate enterprise
licence and is never taken) is a whole-machine opponent:
learn design and extract parts only, never take it whole,
or it becomes a second agent authority beside Jarvis.
Pinned dev preset only: not bundled, installed or
redistributed. This exit only reports status: it never
imports, installs or runs OpenMausBot, never starts its
bots or virtual machine, and never echoes credentials.
Any run needs Hughes approval first.
"""
from __future__ import annotations

import shutil
from typing import Any, Dict

__all__ = ["openmausbot_status"]


def openmausbot_status() -> Dict[str, Any]:
    # Presence probe only; the agent is never executed.
    present = shutil.which("openmausbot") is not None
    return {
        "provider": "openmausbot",
        "licence": "Apache-2.0",
        "installed": present,
        "installed_version": None,
        "bundled": False,
        "runs_agent": False,
        "second_authority": False,
        "approval_required": True,
        "note": "status only; whole-machine opponent preset, "
                "not bundled or installed (own bots/model/"
                "virtual machine would be a second "
                "authority, repository about 1.28GB, "
                "enterprise/ under separate licence never "
                "taken), learn design and extract parts "
                "only, any run needs Hughes approval",
    }
