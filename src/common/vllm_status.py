"""vLLM status single exit (Hughes 2026-12-30 batch 27).

vLLM (vllm-project/vllm, Apache-2.0, 99,915 stars read
2026-12-30; PyPI vllm 0.36.0 manylinux x86_64 wheel
217,277,719 bytes) is the mature high-throughput local LLM
serving engine part for Jarvis model running. The wheel is
far too heavy to bundle under the disk quota, so it is a
pinned dev preset only: not bundled, installed or
redistributed. This exit only reports status via metadata
and a PATH probe: it never imports, installs or runs vLLM,
never serves a model, and never echoes credentials.
Installing it and serving models with it needs Hughes
approval first.
"""
from __future__ import annotations

import shutil
from importlib import metadata
from typing import Any, Dict

__all__ = ["vllm_status"]


def vllm_status() -> Dict[str, Any]:
    # Metadata + PATH probe only; vLLM itself never runs.
    try:
        installed_version = metadata.version("vllm")
    except metadata.PackageNotFoundError:
        installed_version = None
    return {
        "provider": "vllm",
        "licence": "Apache-2.0",
        "pinned_version": "0.36.0",
        "installed": installed_version is not None
        or shutil.which("vllm") is not None,
        "bundled": False,
        "runs_vllm": False,
        "approval_required": True,
        "note": "status only; mature local LLM serving engine "
                "part preset, not bundled or installed (wheel "
                "about 217MB), install and model serving runs "
                "need Hughes approval",
    }
