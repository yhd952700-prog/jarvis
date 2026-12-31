"""Oxc status single exit (Hughes 2026-12-30 batch 33).

Oxc (oxc-project/oxc, MIT, 24,098 stars read 2026-12-30,
repository about 251MB, oxlint v1.100.0 linux x86_64 gnu
tarball 7,296,725 bytes) is a hot high-performance
JavaScript/TypeScript tooling part (linter/parser/
transformer/minifier). It is a pinned dev preset only:
not bundled, installed or redistributed, never enabled
by default. This exit only reports status via PATH
probe: it never installs or runs Oxc/oxlint, never
lints, parses, transforms or minifies files and never
echoes credentials. Installing it and any run needs
Hughes approval.
"""
from __future__ import annotations

import shutil
from typing import Any, Dict

__all__ = ["oxc_status"]


def oxc_status() -> Dict[str, Any]:
    # PATH probe only; Oxc/oxlint is never executed.
    return {
        "provider": "oxc",
        "licence": "MIT",
        "pinned_version": "oxlint_v1.100.0",
        "cli_present": shutil.which("oxlint") is not None,
        "bundled": False,
        "runs_code": False,
        "approval_required": True,
        "note": "status only; hot JavaScript/TypeScript "
                "tooling part preset, not bundled or "
                "installed, lint/parse/transform/minify "
                "stay off, install and any run need "
                "Hughes approval",
    }
