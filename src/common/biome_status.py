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
Hughes 2026-12-31 winners order approved install: now a
pinned frontend devDependency (frontend/package.json +
package-lock, biome.json, lint:biome script); CI installs it,
local binary not bundled under disk quota.
"""
from __future__ import annotations

from typing import Any, Dict

from src.common.policy_value import path_tool_status

__all__ = ["biome_status"]


def biome_status() -> Dict[str, Any]:
    # PATH probe only; the tool itself is never executed.
    return path_tool_status('biome', 'MIT OR Apache-2.0', ('biome',), 'runs_biome', 'frontend devDependency pinned 2.6.12 (package-lock + biome.json + lint:biome); status probe only, CI installs and runs it, local binary not bundled (about 86MB)', pinned_version='2.6.12')
