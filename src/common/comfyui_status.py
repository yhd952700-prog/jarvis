"""ComfyUI status single exit (Hughes 2026-12-30 batch 31).

ComfyUI (comfyanonymous/ComfyUI, GPL-3.0, 153,991 stars
read 2026-12-30; repo about 113MB) is the mature node
graph image/video generation part. GPL-3.0 is restricted:
no code is taken, copied or redistributed; design only,
with permissive alternatives preferred for real wiring.
This exit only reports status via a PATH probe: it never
installs or runs ComfyUI, never generates media, and
never echoes credentials. Installing it and generating
with it needs Hughes approval first.
"""
from __future__ import annotations

from typing import Any, Dict

from src.common.policy_value import path_tool_status

__all__ = ["comfyui_status"]


def comfyui_status() -> Dict[str, Any]:
    # PATH probe only; the tool itself is never executed.
    return path_tool_status('ComfyUI', 'GPL-3.0', ('comfyui', 'comfy'), 'runs_comfyui', 'status only; GPL-3.0 restricted, no code taken, node graph image/video part preset not bundled or installed (repo about 113MB), install and generation runs need Hughes approval')
