"""garak status single exit (Hughes 2026-12-30 batch 5).

NVIDIA garak (Apache-2.0) is pinned in the dev extra only: LLM
red-team scanning of own/authorized targets in an isolated dev
environment, never runtime, never shipped, never default-network.
This status probe never imports garak (heavy probe set); presence
via find_spec, version via package metadata only.
"""
from __future__ import annotations

import importlib.util
import sys


def garak_status() -> dict:
    if "garak" in sys.modules:
        installed = sys.modules["garak"] is not None
    else:
        try:
            installed = importlib.util.find_spec("garak") is not None
        except Exception:
            installed = False
    ver = None
    if installed:
        try:
            from importlib.metadata import version

            ver = version("garak")
        except Exception:
            ver = None
    return {
        "provider": "garak",
        "installed": installed,
        "sdk_version": ver,
        "note": "dev-only LLM red-team scanner for own/authorized "
                "targets; status only, not shipped, not run here",
    }


__all__ = ["garak_status"]
