"""goose status single exit (Hughes 2026-12-30 batch 14).

goose (aaif-goose/goose, Apache-2.0, about 58k stars read
2026-12-30; whole-machine local AI agent from Block, now an
Agentic AI Foundation project, desktop app plus CLI with MCP
extensions and its own agent loop) is a whole-machine
opponent: learn design and extract parts only, never take it
whole, or it becomes a second agent authority beside Jarvis.
Pinned dev preset only: not bundled, installed or
redistributed. This exit only reports status: it never
imports, installs or runs goose, never starts its agent
loop, and never echoes credentials. Any run needs Hughes
approval first.
"""
from __future__ import annotations

import shutil
from typing import Any, Dict

__all__ = ["goose_status"]


def goose_status() -> Dict[str, Any]:
    # Presence probe only; the agent is never executed.
    present = shutil.which("goose") is not None
    return {
        "provider": "goose",
        "licence": "Apache-2.0",
        "installed": present,
        "installed_version": None,
        "bundled": False,
        "runs_agent": False,
        "second_authority": False,
        "approval_required": True,
        "note": "status only; whole-machine opponent preset, "
                "not bundled or installed (own agent loop "
                "would be a second authority), learn design "
                "and extract parts only, any run needs "
                "Hughes approval",
    }
