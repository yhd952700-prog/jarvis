"""FunASR status single exit (Hughes 2026-12-30 batch 12).

funasr 1.5.0 (MIT, Copyright (c) 2025 FunASR, LICENSE read from
the official PyPI wheel; wheel 1,050,748 bytes, 76 declared
dependencies) is the ModelScope speech-recognition toolkit. It
is a pinned dev preset, not bundled or redistributed, and not a
second STT authority: faster-whisper stays the sole shipped STT
authority in src/voice/stt.py, FunASR is only the documented
fallback. Its 76-dependency tree conflicts with the locked set,
so it is never installed into the shipped environment; it only
runs when Hughes approves ASR of his own/authorised audio. No
telemetry/posthog/analytics code was found in the shipped
wheel's Python sources. This exit only reports status via
find_spec and package metadata: it never imports funasr
(importing it would load the model stack), never runs ASR,
never reads audio, and never echoes credentials.
"""
from __future__ import annotations

import importlib.util
from importlib import metadata
from typing import Any, Dict, Optional

__all__ = ["PINNED_VERSION", "PRESET_ARGS", "funasr_status"]

PINNED_VERSION = "1.5.0"

PRESET_ARGS = (
    "pip",
    "install",
    f"funasr=={PINNED_VERSION}",
)


def _installed_version() -> Optional[str]:
    if importlib.util.find_spec("funasr") is None:
        return None
    try:
        return metadata.version("funasr")
    except metadata.PackageNotFoundError:
        return None


def funasr_status() -> Dict[str, Any]:
    version = _installed_version()
    return {
        "provider": "funasr",
        "pinned_version": PINNED_VERSION,
        "licence": "MIT",
        "installed": version is not None,
        "installed_version": version,
        "preset_args": list(PRESET_ARGS),
        "bundled": False,
        "runs_asr": False,
        "note": "status only; dev-time ASR preset pinned, "
                "not bundled, faster-whisper stays sole shipped "
                "STT authority, running ASR needs Hughes "
                "approval and own/authorised audio only",
    }
