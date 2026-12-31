"""Ollama status single exit (Hughes 2026-12-30 batch 29).

Ollama (ollama/ollama, MIT, 191,974 stars read 2026-12-30;
release v0.40.26 linux amd64 asset 1,757,318,934 bytes) is
the mature local LLM runner part for Jarvis model running.
The release asset is far too heavy to bundle under the disk
quota, so it is a pinned dev preset only: not bundled,
installed or redistributed. This exit only reports status
via a PATH probe: it never installs or runs Ollama, never
pulls or serves a model, and never echoes credentials.
Installing it and running models with it needs Hughes
approval first.
"""
from __future__ import annotations

import shutil
from typing import Any, Dict

__all__ = ["ollama_status"]


def ollama_status() -> Dict[str, Any]:
    # PATH probe only; Ollama itself never runs.
    return {
        "provider": "ollama",
        "licence": "MIT",
        "pinned_version": "0.40.26",
        "installed": shutil.which("ollama") is not None,
        "bundled": False,
        "runs_ollama": False,
        "approval_required": True,
        "note": "status only; mature local LLM runner part "
                "preset, not bundled or installed (linux "
                "asset about 1.76GB), install and model "
                "runs need Hughes approval",
    }
