"""Three.js status single exit (SBOM winner batch 23).

Three.js (mrdoob/three.js, MIT, Copyright (c) 2010-2026
three.js authors, licence text in
docs/compliance/licenses/ThreeJs-MIT.txt) is the sole 3D
engine authority: frontend/package.json declares ^0.188.0,
package-lock pins 0.188.0 (r188), and the lazy 3D Living
office chunk (ui2-clean/assets/living-3d.js) dynamic-imports
it only when Hughes opens the 3D secondary view. The exact
revision is pinned by src/common/render_value.py
(THREE_PINNED_REVISION, refuse_second_engine). This exit only
reports status: it never installs or runs three, never
renders a scene and never echoes credentials. Product
rendering stays on the declared lazy chunk; any other run
needs Hughes approval.
"""
from __future__ import annotations

from typing import Any, Dict

from src.common.policy_value import cli_tool_status

__all__ = ["three_status"]


def three_status() -> Dict[str, Any]:
    return cli_tool_status('three', 'MIT', '0.188.0', 'three', 'status only; sole 3D engine authority (frontend lazy 3D Living office chunk, package-lock pin r188, render_value pinned revision), no second 3D engine, rendering stays on the declared chunk, any other run needs Hughes approval')
