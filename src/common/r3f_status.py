"""React Three Fiber status single exit (SBOM winner batch 23).

@react-three/fiber (pmndrs/react-three-fiber, MIT, upstream
LICENSE verbatim Copyright (c) 2019-2025 Poimandres; the npm
tarball carries the MIT licence field but no LICENSE file)
is the React renderer layer over Three.js, proven whole in
the batch 23 Actions POC at 8.18.0 -- the last 8.x line,
whose peer range (react >=18 <19, three >=0.133) pairs with
the shipped frontend react 18.3.1 and three 0.188.0 (fiber/
react majors pair 8<->18, 9<->19). It is a pinned preset
only: not a frontend dependency, not bundled, installed or
redistributed, and it does not become a second scene/UI
authority in this batch -- three stays the sole 3D engine
and the imperative living3d chunk stays the shipped scene
authority until a QG/Hughes ruling wires a declarative
layer. This exit only reports status: it never installs or
runs fiber, never renders a scene and never echoes
credentials. Installing it and any run needs Hughes
approval.
"""
from __future__ import annotations

from typing import Any, Dict

from src.common.policy_value import cli_tool_status

__all__ = ["r3f_status"]


def r3f_status() -> Dict[str, Any]:
    return cli_tool_status('@react-three/fiber', 'MIT', '8.18.0', 'react-three-fiber', 'status only; React renderer preset over three (sole 3D engine), not a frontend dependency or second scene authority, declarative wiring needs QG/Hughes ruling, install and any run need Hughes approval')
