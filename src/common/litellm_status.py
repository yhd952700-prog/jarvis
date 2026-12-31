"""LiteLLM status single exit (Hughes 2026-12-30 batch 14).

litellm 1.116.0 (MIT core, Copyright (c) 2023 Berri AI, LICENSE
read at the v1.116.0 tag; the litellm/enterprise/ directory is
separately licensed and is never taken) is the model gateway
toolkit. PyPI wheel is about 58 MB with 132 declared
dependencies, so it is a pinned dev preset, not bundled or
redistributed, and not a second model-routing authority:
src/ai/model_router.py stays the sole shipped routing
authority, LiteLLM is only the documented fallback. Its
telemetry package is consent-gated with an empty default
consent (OFF) in the shipped sources, and this exit never
imports litellm at all, so no telemetry code can load. It
only runs when Hughes approves routing over his own keys.
This exit only reports status via find_spec and package
metadata: never imports litellm, never routes a model call,
never reads keys, and never echoes credentials.
"""
from __future__ import annotations

from typing import Any, Dict, Optional

from src.common.policy_value import installed_version_or_none, preset_status

__all__ = ["PINNED_VERSION", "PRESET_ARGS", "litellm_status"]

PINNED_VERSION = "1.116.0"

PRESET_ARGS = (
    "pip",
    "install",
    f"litellm=={PINNED_VERSION}",
)


def _installed_version() -> Optional[str]:
    return installed_version_or_none("litellm", "litellm")


def litellm_status() -> Dict[str, Any]:
    return preset_status('litellm', PINNED_VERSION, 'MIT',
                         _installed_version(), PRESET_ARGS,
                         'routes_models', 'status only; dev-time model gateway preset pinned, not bundled, enterprise/ never taken, src/ai/model_router stays sole shipped routing authority, running routing needs Hughes approval and his own keys only')
