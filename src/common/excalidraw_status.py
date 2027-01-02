"""excalidraw status single exit (SBOM batch 33).

@excalidraw/excalidraw 0.18.1 (excalidraw, MIT verbatim
upstream LICENSE at v0.18.1 Copyright (c) 2020
Excalidraw; npm tarball package.json license MIT, no
LICENSE file in tarball as read; sha512 integrity
pinned in scripts/excalidraw_geopy_poc.py; Excalidraw+
hosted collaboration never taken) is proven whole in
the batch 33 Actions POC (convert elements,
serialize/restore round-trip, scene version, bounds,
exportToSvg in jsdom). Division: locked workbench stays
sole shipped UI authority and
render_value.judged_design_system_component stays sole
shipped design-component judgement -- excalidraw is a
queue class-2 pinned preset only, not bundled, no
frontend dependency, no second whiteboard authority,
src zero excalidraw import. This exit only reports
status; it never runs excalidraw. Installing it and any
wiring needs Hughes approval.
"""
from __future__ import annotations

from typing import Any, Dict

from src.common.policy_value import cli_tool_status

__all__ = ["excalidraw_status"]


def excalidraw_status() -> Dict[str, Any]:
    return cli_tool_status(
        'excalidraw', 'MIT', '0.18.1', 'excalidraw',
        'status only; whiteboard preset, locked workbench '
        'stays sole UI authority, render_value stays sole '
        'design-component judgement, wiring needs '
        'QG/Hughes ruling')
