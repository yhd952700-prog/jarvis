"""Agent-Reach status single exit (Hughes 2026-12-30 batch 22).

Agent-Reach (Panniantong/Agent-Reach, MIT, 131,240 stars and
about 3.6MB repository read 2026-12-30; PyPI agent-reach
1.6.3, deps requests/loguru/pyyaml/yt-dlp) is a hot 2026
internet-eyes part: one CLI to search and read web, YouTube,
GitHub, V2EX and social platforms. Several channels need
login cookies, which carries account-ban risk, so it is a
pinned dev preset only: not bundled, installed or
redistributed, never enabled by default. This exit only
reports status via distribution metadata and PATH probe: it
never imports agent_reach, never runs a reader, never reads
cookies and never echoes credentials. Installing it and any
read, above all cookie channels, needs Hughes approval.
"""
from __future__ import annotations

import shutil
from importlib import metadata
from typing import Any, Dict, Optional

__all__ = ["agent_reach_status"]


def _installed_version() -> Optional[str]:
    try:
        return metadata.version("agent-reach")
    except metadata.PackageNotFoundError:
        return None


def agent_reach_status() -> Dict[str, Any]:
    # Metadata/PATH probe only; agent_reach is never imported.
    version = _installed_version()
    return {
        "provider": "agent-reach",
        "licence": "MIT",
        "pinned_version": "1.6.3",
        "installed": version is not None,
        "installed_version": version,
        "cli_present": shutil.which("agent-reach") is not None,
        "bundled": False,
        "runs_reader": False,
        "approval_required": True,
        "note": "status only; hot internet-eyes part preset, "
                "not bundled or installed, cookie channels "
                "carry account-ban risk and stay off, "
                "install and any read need Hughes approval",
    }
