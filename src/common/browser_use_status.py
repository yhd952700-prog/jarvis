"""Browser Use status single exit (Hughes 2026-12-30 batch 8).

browser-use 1.0.12 (MIT, Copyright (c) 2024 Gregor Zunic,
LICENSE read from the PyPI wheel; about 125k stars) is the
full browser-agent stack. Its light core cdp-use already
shipped in batch 2 as the CDP protocol exit; the full stack
(wheel 311,804 bytes, 10 declared deps incl. pydantic-ai,
google-genai, mcp) is a second browser-agent authority next
to the shipped browser control, and its telemetry is ON by
default (ANONYMIZED_TELEMETRY defaults true in shipped
config.py; false turns it off), so it is a pinned dev preset,
not bundled or redistributed. It only runs when Hughes
approves a browser task on his own or authorised sites with
telemetry hard off. This exit only reports status via
find_spec and package metadata: never imports browser_use,
never starts a browser, never reads pages, and never echoes
credentials.
"""
from __future__ import annotations

import importlib.util
from importlib import metadata
from typing import Any, Dict, Optional

__all__ = ["PINNED_VERSION", "TELEMETRY_OFF_ENV",
           "browser_use_status"]

PINNED_VERSION = "1.0.12"

# Upstream telemetry defaults ON; any approved run must set
# this hard off (browser_use/config.py ANONYMIZED_TELEMETRY).
TELEMETRY_OFF_ENV = {"ANONYMIZED_TELEMETRY": "false"}


def _installed_version() -> Optional[str]:
    if importlib.util.find_spec("browser_use") is None:
        return None
    try:
        return metadata.version("browser-use")
    except metadata.PackageNotFoundError:
        return None


def browser_use_status() -> Dict[str, Any]:
    version = _installed_version()
    return {
        "provider": "browser-use",
        "pinned_version": PINNED_VERSION,
        "licence": "MIT",
        "installed": version is not None,
        "installed_version": version,
        "telemetry_off_env": dict(TELEMETRY_OFF_ENV),
        "bundled": False,
        "runs_browser": False,
        "note": "status only; dev-time browser-agent preset "
                "pinned, not bundled, cdp-use stays the "
                "shipped CDP exit, telemetry defaults on "
                "upstream so ANONYMIZED_TELEMETRY=false is "
                "hard-required, running a browser task needs "
                "Hughes approval and own/authorised sites "
                "only",
    }
