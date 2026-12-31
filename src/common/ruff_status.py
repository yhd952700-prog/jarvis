"""Ruff status single exit (Hughes 2026-12-30 batch 28).

Ruff (astral-sh/ruff, MIT, 52,335 stars read 2026-12-30,
latest release 0.17.8 linux x64 tarball 10,288,236 bytes)
is a hot Python linter/formatter part. It is a pinned dev
preset only: not bundled, installed or redistributed, never
enabled by default. This exit only reports status via PATH
probe: it never installs or runs Ruff, never lints or
formats files and never echoes credentials. Installing it
and any run needs Hughes approval.
"""
from __future__ import annotations

import shutil
from typing import Any, Dict

__all__ = ["ruff_status"]


def ruff_status() -> Dict[str, Any]:
    # PATH probe only; ruff is never executed.
    return {
        "provider": "ruff",
        "licence": "MIT",
        "pinned_version": "0.17.8",
        "cli_present": shutil.which("ruff") is not None,
        "bundled": False,
        "runs_code": False,
        "approval_required": True,
        "note": "status only; hot Python linter/formatter "
                "part preset, not bundled or installed, "
                "lint/format stays off, install and any "
                "run need Hughes approval",
    }
