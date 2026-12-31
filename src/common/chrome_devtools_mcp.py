"""Chrome DevTools MCP single exit (Hughes 2026-12-30 hot-2026).

chrome-devtools-mcp 1.17.0 (BSD-3-Clause, Copyright 2026 The
Chromium Authors; npm unpacked 9,905,436 bytes, zero deps,
LICENSE + --help + --version read from the real package) is the
sole authority for the Chrome DevTools MCP preset shape. It is
invoked via npx, not bundled or redistributed. The preset was
unpinned @latest with only usage statistics off; audit gaps
(2026-12-29) were unredacted network headers, CrUX URL sending,
evaluate_script and file navigations on by default, and a real
profile. Hardened args below close those defaults; enabling the
preset stays Hughes's explicit action (default disabled) and
live browser control stays approval-gated. This exit only
reports status: it never launches a browser, never connects to
Chrome, and never echoes credentials.
"""
from __future__ import annotations

import shutil
from typing import Any, Dict

__all__ = ["PINNED_VERSION", "PRESET_ARGS", "chrome_devtools_status"]

PINNED_VERSION = "1.17.0"

PRESET_ARGS = (
    "-y",
    f"chrome-devtools-mcp@{PINNED_VERSION}",
    "--no-usage-statistics",
    "--no-performance-crux",
    "--redactNetworkHeaders",
    "--no-javascript-evaluation",
    "--no-file-navigations",
    "--isolated",
)


def chrome_devtools_status() -> Dict[str, Any]:
    return {
        "provider": "chrome-devtools-mcp",
        "pinned_version": PINNED_VERSION,
        "licence": "BSD-3-Clause",
        "npx_available": shutil.which("npx") is not None,
        "preset_args": list(PRESET_ARGS),
        "redacts_network_headers": True,
        "usage_statistics": False,
        "performance_crux": False,
        "javascript_evaluation": False,
        "file_navigations": False,
        "isolated_profile": True,
        "launches_browser": False,
        "connects_to_browser": False,
        "note": "status only; preset default disabled, enabling it "
                "is Hughes's explicit action, live browser control "
                "stays approval-gated",
    }
