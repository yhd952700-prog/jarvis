"""esbuild status single exit (Hughes 2026-12-30 batch 36).

esbuild (evanw/esbuild, MIT, 40,406 stars read 2026-12-30,
repository about 21MB, npm esbuild 0.28.2 unpacked
147,361 bytes) is a hot JavaScript/TypeScript bundler and
minifier part. It is a pinned dev preset only: not bundled,
installed or redistributed, never enabled by default. This
exit only reports status via PATH probe: it never installs
or runs esbuild, never bundles, transpiles or minifies
files and never echoes credentials. Installing it and any
run needs Hughes approval.
"""
from __future__ import annotations

from typing import Any, Dict

from src.common.policy_value import cli_tool_status

__all__ = ["esbuild_status"]


def esbuild_status() -> Dict[str, Any]:
    return cli_tool_status('esbuild', 'MIT', '0.28.2', 'esbuild', 'status only; hot JavaScript/TypeScript bundler/minifier part preset, not bundled or installed, bundle/transpile/minify stay off, install and any run need Hughes approval')
