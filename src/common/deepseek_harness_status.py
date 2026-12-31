"""DeepSeek Harness status single exit (Hughes 2026-12-30 batch 17).

DeepSeek Harness (deepseek-ai/deepseek-harness, MIT, 302,989
stars and about 550MB repository read 2026-12-30; whole-machine
plugin-first agent harness with its own runtime, local Web UI,
MCP import and computer use, still developer preview with
compatibility-breaking changes promised) is a whole-machine
opponent: learn design and extract parts only, never take it
whole, or it becomes a second agent authority beside Jarvis.
Pinned dev preset only: not bundled, installed or
redistributed. This exit only reports status: it never
imports, installs or runs DeepSeek Harness, never starts its
runtime or Web UI, and never echoes credentials. Any run
needs Hughes approval first.
"""
from __future__ import annotations

import shutil
from typing import Any, Dict

__all__ = ["deepseek_harness_status"]


def deepseek_harness_status() -> Dict[str, Any]:
    # Presence probe only; the harness is never executed.
    present = shutil.which("dsh") is not None
    return {
        "provider": "deepseek-harness",
        "licence": "MIT",
        "installed": present,
        "installed_version": None,
        "bundled": False,
        "runs_agent": False,
        "second_authority": False,
        "approval_required": True,
        "note": "status only; whole-machine opponent preset, "
                "not bundled or installed (own plugin runtime/"
                "local Web UI/MCP import/computer use would "
                "be a second authority, repository about "
                "550MB, developer preview with breaking "
                "changes), learn design and extract parts "
                "only, any run needs Hughes approval",
    }
