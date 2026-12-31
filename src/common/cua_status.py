"""Cua computer-use single exit (Hughes 2026-12-30 hot-2026).

trycua/cua (37458 stars, MIT) native wheel is 63-68MB; its light
core cua-computer 0.5.19 (MIT, 119793-byte wheel, isolated
metadata read) is declared as optional extra ``cua``. cua-core
hard-depends posthog and ``import computer`` records a telemetry
event unless DO_NOT_TRACK / CUA_TELEMETRY=0, so this exit never
imports computer: find_spec + distribution metadata only, with
the hard-off env any future live wiring must set before import.
Live desktop control stays approval-gated and is not enabled
here; status only, never controls a desktop, never echoes
credentials.
"""
from __future__ import annotations

import importlib.util
from importlib import metadata
from typing import Any, Dict

__all__ = ["PINNED_VERSION", "TELEMETRY_ENV", "cua_status"]

PINNED_VERSION = "0.5.19"

TELEMETRY_ENV = {"DO_NOT_TRACK": "1", "CUA_TELEMETRY": "0"}


def cua_status() -> Dict[str, Any]:
    installed = importlib.util.find_spec("computer") is not None
    version = None
    if installed:
        try:
            version = metadata.version("cua-computer")
        except metadata.PackageNotFoundError:
            version = None
    return {
        "provider": "cua-computer",
        "pinned_version": PINNED_VERSION,
        "installed": installed,
        "installed_version": version,
        "licence": "MIT",
        "telemetry": False,
        "telemetry_env": dict(TELEMETRY_ENV),
        "imports_computer": False,
        "controls_desktop": False,
        "note": "status only; telemetry hard-off env required before "
                "any import, live desktop control stays "
                "approval-gated and is not enabled here",
    }
