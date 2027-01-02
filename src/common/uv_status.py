"""uv status single exit (Hughes 2026-12-30 batch 32).

uv (astral-sh/uv, MIT OR Apache-2.0, 94,091 stars read 2026-12-30,
latest release 0.14.0 linux x86_64 tarball 17,300,110 bytes)
is a hot Python package/project manager part. It is a pinned
dev preset only: not bundled, installed or redistributed,
never enabled by default. This exit only reports status via
PATH probe: it never installs or runs uv, never resolves,
syncs or installs packages and never echoes credentials.
Installing it and any run needs Hughes approval.
"""
from __future__ import annotations

from typing import Any, Dict

from src.common.policy_value import cli_tool_status

__all__ = ["uv_status"]


def uv_status() -> Dict[str, Any]:
    return cli_tool_status('uv', 'MIT OR Apache-2.0', '0.14.0', 'uv', 'status only; hot Python package/project manager part preset, not bundled or installed, package operations stay off, install and any run need Hughes approval')
