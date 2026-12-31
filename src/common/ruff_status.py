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

from typing import Any, Dict

from src.common.policy_value import cli_tool_status

__all__ = ["ruff_status"]


def ruff_status() -> Dict[str, Any]:
    return cli_tool_status('ruff', 'MIT', '0.17.8', 'ruff', 'status only; hot Python linter/formatter part preset, not bundled or installed, lint/format stays off, install and any run need Hughes approval')
