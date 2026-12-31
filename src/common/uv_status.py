"""uv status single exit (Hughes 2026-12-30 batch 32).

uv (astral-sh/uv, Apache-2.0, 94,091 stars read 2026-12-30,
latest release 0.14.0 linux x86_64 tarball 17,300,110 bytes)
is a hot Python package/project manager part. It is a pinned
dev preset only: not bundled, installed or redistributed,
never enabled by default. This exit only reports status via
PATH probe: it never installs or runs uv, never resolves,
syncs or installs packages and never echoes credentials.
Installing it and any run needs Hughes approval.
"""
from __future__ import annotations

import shutil
from typing import Any, Dict

__all__ = ["uv_status"]


def uv_status() -> Dict[str, Any]:
    # PATH probe only; uv is never executed.
    return {
        "provider": "uv",
        "licence": "Apache-2.0",
        "pinned_version": "0.14.0",
        "cli_present": shutil.which("uv") is not None,
        "bundled": False,
        "runs_code": False,
        "approval_required": True,
        "note": "status only; hot Python package/project "
                "manager part preset, not bundled or "
                "installed, package operations stay off, "
                "install and any run need Hughes approval",
    }
