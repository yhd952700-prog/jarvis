"""rolldown status single exit (Hughes 2026-12-30 batch 35).

rolldown (rolldown/rolldown, MIT, 14,202 stars read
2026-12-30, repository about 95MB, npm rolldown 1.6.0
unpacked 1,088,244 bytes plus native binding) is a hot
Rust bundler for JavaScript/TypeScript with a
Rollup-compatible API. It is a pinned dev preset only:
not bundled, installed or redistributed, never enabled
by default. This exit only reports status via PATH
probe: it never installs or runs rolldown, never
bundles files and never echoes credentials. Installing
it and any run needs Hughes approval.
"""
from __future__ import annotations

import shutil
from typing import Any, Dict

__all__ = ["rolldown_status"]


def rolldown_status() -> Dict[str, Any]:
    # PATH probe only; rolldown is never executed.
    return {
        "provider": "rolldown",
        "licence": "MIT",
        "pinned_version": "1.6.0",
        "cli_present": shutil.which("rolldown") is not None,
        "bundled": False,
        "runs_code": False,
        "approval_required": True,
        "note": "status only; hot JavaScript/TypeScript "
                "bundler part preset, not bundled or "
                "installed, bundling stays off, install "
                "and any run need Hughes approval",
    }
