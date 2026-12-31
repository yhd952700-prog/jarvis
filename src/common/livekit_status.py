"""LiveKit status single exit (Hughes 2026-12-30 batch 7).

LiveKit agents (Apache-2.0) full framework is 127 dependencies and
pins aiohttp~=3.10 against the locked aiohttp, so it is not bundled;
the light server SDK livekit-api 2.1.0 (Apache-2.0, 8 dependencies,
deps already locked except livekit-protocol/types-protobuf) is
declared in the voice extra for room/token work. This probe never
imports livekit.api and never echoes credentials: presence via
find_spec, version via package metadata, configured via env
presence booleans only. Creating rooms/tokens needs Hughes keys
plus approval and is not done here.
"""
from __future__ import annotations

import importlib.util
import os
import sys


def livekit_status() -> dict:
    if "livekit.api" in sys.modules:
        installed = sys.modules["livekit.api"] is not None
    else:
        try:
            installed = (
                importlib.util.find_spec("livekit.api") is not None)
        except Exception:
            installed = False
    ver = None
    if installed:
        try:
            from importlib.metadata import version

            ver = version("livekit-api")
        except Exception:
            ver = None
    configured = bool(
        os.environ.get("LIVEKIT_URL")
        and os.environ.get("LIVEKIT_API_KEY")
        and os.environ.get("LIVEKIT_API_SECRET"))
    return {
        "provider": "LiveKit",
        "installed": installed,
        "sdk_version": ver,
        "configured": configured,
        "note": "livekit-api server SDK only; LiveKit agents "
                "framework not bundled (127 deps, aiohttp pin "
                "conflict); room/token creation needs Hughes "
                "keys plus approval, not run here, no secret "
                "echoed",
    }


__all__ = ["livekit_status"]
