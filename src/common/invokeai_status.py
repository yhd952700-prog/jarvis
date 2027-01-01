"""InvokeAI image status single exit (逐面换开源图像面).

选一: InvokeAI (invoke-ai/InvokeAI, Apache-2.0 app code,
PyPI whole official set, pinned 7.0.1, Python 3.12 only)
over ComfyUI (GPL-3.0 restricted, design only, existing
src/common/comfyui_status.py status-only exit). Whole
official usage = uv venv py3.12 + uv pip install
invokeai==7.0.1 --torch-backend=<backend> + invokeai-web
--root <root> serving UI/API on 127.0.0.1:9090, proven by
scripts/invokeai_poc.py on the image-verify Actions runner
(heavy: torch + GB model weights, never on this host).

Boundary (honest, no fake green): shipped image authority
stays Pollinations + PIL procedural fallback
(src/media/providers.py, src/ai/tools/media_tools.py).
InvokeAI is a second image-generation authority with its
own server/DB/model store; real generation needs a GPU
(SD1.5 4GB VRAM min) and per-model licences (SD OpenRAIL,
FLUX.1 schnell Apache-2.0, dev non-commercial, PiD weights
non-commercial excluded). Wiring it needs an authority
ruling first. This exit only reports status; zero
self-built lines deleted.
"""
from __future__ import annotations

from typing import Any

from src.common.policy_value import path_tool_status

__all__ = ["invokeai_status"]


def invokeai_status() -> dict[str, Any]:
    # PATH probe only; the tool itself is never executed.
    return path_tool_status(
        'InvokeAI', 'Apache-2.0', ('invokeai-web',),
        'runs_invokeai',
        'status only; Apache-2.0 whole official set 7.0.1 '
        'evaluated over ComfyUI (GPL-3.0 restricted, design '
        'only); heavy torch + GB model weights + GPU, '
        'Actions POC only, Pollinations/procedural stays '
        'shipped image authority, Hughes ruling 2027-01-01 connect entry invokeai-check when used, authority ruling done '
        'before wiring, zero self-built deleted',
        pinned_version='7.0.1')
