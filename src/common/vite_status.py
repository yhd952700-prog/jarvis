"""vite status single exit (SBOM winner batch 17).

vite (vitejs/vite, MIT, npm tarball LICENSE.md verbatim,
Copyright (c) 2019-present, VoidZero Inc. and Vite
contributors, bundled-dependency licences noted in the
tarball) is the frontend build authority: every frontend
build:* script runs vite build, frontend/package.json
declares ^5.4.10 and package-lock pins 5.4.21. This exit
only reports status via PATH probe: it never installs or
runs vite, never builds or serves files and never echoes
credentials. Product builds stay on the declared frontend
scripts; any other run needs Hughes approval.
"""
from __future__ import annotations

from typing import Any, Dict

from src.common.policy_value import cli_tool_status

__all__ = ["vite_status"]


def vite_status() -> Dict[str, Any]:
    return cli_tool_status('vite', 'MIT', '5.4.21', 'vite', 'status only; frontend build authority (frontend build:* scripts, package-lock pin), not bundled in product, build/serve stay on declared scripts, any other run needs Hughes approval')
