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

from typing import Any, Dict

from src.common.policy_value import path_tool_status

__all__ = ["ollama_status"]


def ollama_status() -> Dict[str, Any]:
    # PATH probe only; the tool itself is never executed.
    return path_tool_status('ollama', 'MIT', ('ollama',), 'runs_ollama', 'status only; mature local LLM runner part preset, not bundled or installed (linux asset about 1.76GB), install and model runs need Hughes approval', pinned_version='0.40.26')
