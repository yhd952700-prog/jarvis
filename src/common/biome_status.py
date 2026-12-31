"""Biome status single exit (Hughes 2026-12-30 batch 23).

Biome (biomejs/biome, MIT OR Apache-2.0, 26,613 stars read
2026-12-30; npm @biomejs/biome 2.6.12 unpacked 1,239,519
bytes, platform binary @biomejs/cli-linux-x64 unpacked
86,377,478 bytes) is a mature JS/TS/JSON/CSS formatter,
linter and assist part for the Jarvis frontend. The platform
binary is too heavy to bundle under the disk quota, so it is
a pinned dev preset only: not bundled, installed or
redistributed. This exit only reports status via a PATH
probe: it never imports, installs or runs Biome, never
formats or lints Hughes files, and never echoes credentials.
Installing it and running it on the frontend needs Hughes
approval first.
"""
from __future__ import annotations

import shutil
from typing import Any, Dict

__all__ = ["biome_status"]


def biome_status() -> Dict[str, Any]:
    # PATH probe only; biome itself is never executed.
    found = shutil.which("biome")
    return {
        "provider": "biome",
        "licence": "MIT OR Apache-2.0",
        "pinned_version": "2.6.12",
        "installed": found is not None,
        "bundled": False,
        "runs_biome": False,
        "approval_required": True,
        "note": "status only; mature frontend formatter/linter "
                "part preset, not bundled or installed "
                "(platform binary about 86MB), install and "
                "format/lint runs need Hughes approval",
    }
