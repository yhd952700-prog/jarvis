"""Deno status single exit (Hughes 2026-12-30 batch 26).

Deno (denoland/deno, MIT, 109,137 stars read 2026-12-30,
latest release v2.9.10 linux x64 zip 43,006,120 bytes) is a
hot JavaScript/TypeScript runtime part. Bundling a second
JS runtime beside the shipped Node sidecar would create a
second runtime authority, so it is a pinned dev preset only:
not bundled, installed or redistributed, never enabled by
default. This exit only reports status via PATH probe: it
never installs or runs Deno, never executes code and never
echoes credentials. Installing it and any run needs Hughes
approval.
"""
from __future__ import annotations

import shutil
from typing import Any, Dict

__all__ = ["deno_status"]


def deno_status() -> Dict[str, Any]:
    # PATH probe only; deno is never executed.
    return {
        "provider": "deno",
        "licence": "MIT",
        "pinned_version": "2.9.10",
        "cli_present": shutil.which("deno") is not None,
        "bundled": False,
        "runs_code": False,
        "approval_required": True,
        "note": "status only; hot JS/TS runtime part preset, "
                "not bundled or installed, code execution "
                "stays off, install and any run need "
                "Hughes approval",
    }
