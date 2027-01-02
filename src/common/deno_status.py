"""Deno status single exit (Hughes 2026-12-30 batch 26).

Deno (denoland/deno, MIT, Copyright 2018-2026 the Deno
authors, upstream LICENSE.md verbatim; 109,137 stars read
2026-12-30, release v2.9.10 linux x64 zip 43,006,120
bytes, sha256 8ce63c0f pinned in tools-verify) is a hot
JavaScript/TypeScript runtime part, proven whole in the
SBOM batch 24 Actions POC (TypeScript run with explicit
--allow-read, permission-denied fail-closed, deno check,
optimum cross-checked against node). Bundling a second JS
runtime beside the shipped Node 24.24.0 (.nvmrc pin) would
create a second runtime authority, so Node stays the sole
JS/TS runtime authority and deno is a pinned preset only
(queue class 3 duplicate loser, proven not promoted):
not bundled, installed or redistributed, never enabled by
default. This exit only reports status via PATH probe: it
never installs or runs Deno, never executes code and never
echoes credentials. Installing it and any run needs Hughes
approval.
"""
from __future__ import annotations

from typing import Any, Dict

from src.common.policy_value import cli_tool_status

__all__ = ["deno_status"]


def deno_status() -> Dict[str, Any]:
    return cli_tool_status('deno', 'MIT', '2.9.10', 'deno', 'status only; hot JS/TS runtime part preset, not bundled or installed, code execution stays off, install and any run need Hughes approval')
