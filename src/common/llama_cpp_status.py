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

from typing import Any, Dict

from src.common.policy_value import path_tool_status

__all__ = ["llama_cpp_status"]


def llama_cpp_status() -> Dict[str, Any]:
    # PATH probe only; the tool itself is never executed.
    return path_tool_status('llama.cpp', 'MIT', ('llama-cli', 'llama-server'), 'runs_llama_cpp', 'status only; mature local LLM inference engine part preset, not bundled or installed (repo about 571MB), install and model runs need Hughes approval', pinned_version='b13895')
