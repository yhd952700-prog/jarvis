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

import shutil
from typing import Any, Dict

__all__ = ["comfyui_status"]


def comfyui_status() -> Dict[str, Any]:
    # PATH probe only; ComfyUI itself never runs.
    found = shutil.which("comfyui") or shutil.which("comfy")
    return {
        "provider": "ComfyUI",
        "licence": "GPL-3.0",
        "installed": found is not None,
        "bundled": False,
        "runs_comfyui": False,
        "approval_required": True,
        "note": "status only; GPL-3.0 restricted, no code "
                "taken, node graph image/video part preset "
                "not bundled or installed (repo about "
                "113MB), install and generation runs need "
                "Hughes approval",
    }
