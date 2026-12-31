"""oxc status single exit (Hughes 2026-12-30 batch 34).

oxc (oxc-project/oxc, MIT, 24,098 stars read 2026-12-30,
repository about 251MB, npm oxlint 1.100.0 unpacked
2,451,924 bytes) is a hot JavaScript/TypeScript linter,
parser and formatter part. It is a pinned dev preset only:
not bundled, installed or redistributed, never enabled by
default. This exit only reports status via PATH probe: it
never installs or runs oxc/oxlint, never lints, parses or
formats files and never echoes credentials. Installing it
and any run needs Hughes approval.
"""
from __future__ import annotations

import shutil
from typing import Any, Dict

__all__ = ["oxc_status"]


def oxc_status() -> Dict[str, Any]:
    # PATH probe only; oxc is never executed.
    return {
        "provider": "oxc",
        "licence": "MIT",
        "pinned_version": "1.100.0",
        "cli_present": shutil.which("oxlint") is not None,
        "bundled": False,
        "runs_code": False,
        "approval_required": True,
        "note": "status only; hot JavaScript/TypeScript "
                "linter/parser/formatter part preset, not "
                "bundled or installed, lint/parse/format "
                "stay off, install and any run need Hughes "
                "approval",
    }
