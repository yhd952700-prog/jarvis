"""llama.cpp status single exit (Hughes 2026-12-30 batch 30).

llama.cpp (ggml-org/llama.cpp, MIT, 141,345 stars read
2026-12-30; repo about 571MB) is the mature local LLM
inference engine part for Jarvis model running. It is a
native binary engine far too heavy to bundle under the
disk quota, so it is a pinned dev preset only: not
bundled, installed or redistributed. This exit only
reports status via a PATH probe: it never installs or
runs llama.cpp, never loads or serves a model, and never
echoes credentials. Installing it and running models
with it needs Hughes approval first.
"""
from __future__ import annotations

import shutil
from typing import Any, Dict

__all__ = ["llama_cpp_status"]


def llama_cpp_status() -> Dict[str, Any]:
    # PATH probe only; llama.cpp itself never runs.
    found = shutil.which("llama-cli") or shutil.which(
        "llama-server")
    return {
        "provider": "llama.cpp",
        "licence": "MIT",
        "installed": found is not None,
        "bundled": False,
        "runs_llama_cpp": False,
        "approval_required": True,
        "note": "status only; mature local LLM inference "
                "engine part preset, not bundled or "
                "installed (repo about 571MB), install "
                "and model runs need Hughes approval",
    }
