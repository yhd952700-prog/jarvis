"""Horizon status single exit (Hughes 2026-12-30 batch 24).

Horizon (Thysrael/Horizon, MIT, 24,564 stars and about
20MB repository read 2026-12-30) is a hot 2026 personal
AI news-radar part: it aggregates and filters news into a
daily signal briefing. Running it means scheduled fetching
of external sources plus model calls, so it is a pinned
dev preset only: not bundled, installed or redistributed,
never enabled by default. This exit only reports status
via distribution metadata and PATH probe: it never imports
horizon, never fetches news, never calls a model and never
echoes credentials. Installing it and any run needs Hughes
approval.
"""
from __future__ import annotations

import shutil
from importlib import metadata
from typing import Any, Dict, Optional

__all__ = ["horizon_status"]


def _installed_version() -> Optional[str]:
    try:
        return metadata.version("horizon")
    except metadata.PackageNotFoundError:
        return None


def horizon_status() -> Dict[str, Any]:
    # Metadata/PATH probe only; horizon is never imported.
    version = _installed_version()
    return {
        "provider": "horizon",
        "licence": "MIT",
        "installed": version is not None,
        "installed_version": version,
        "cli_present": shutil.which("horizon") is not None,
        "bundled": False,
        "runs_radar": False,
        "approval_required": True,
        "note": "status only; hot news-radar part preset, "
                "not bundled or installed, fetching and "
                "model calls stay off, install and any "
                "run need Hughes approval",
    }
