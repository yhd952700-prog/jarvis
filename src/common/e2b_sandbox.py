"""E2B cloud sandbox single exit (Hughes 2026-12-30 voice/doc/obs/sandbox batch).

e2b Python SDK 2.68.1 (MIT License-Expression in wheel METADATA;
upstream repo Apache-2.0) is the sole authority for E2B sandbox
access in Jarvis. Callers must not import e2b elsewhere. This exit
never executes code and never echoes the API key: status only.
Creating a sandbox spends money / needs Hughes's key, so execution
stays behind approval and is not wired in this batch (owed, stated).
"""
from __future__ import annotations

import os
from typing import Any, Dict, Optional

__all__ = ["sandbox_status"]


def sandbox_status() -> Optional[Dict[str, Any]]:
    try:
        import e2b  # noqa: F401
        from importlib.metadata import version
        ver = version("e2b")
    except Exception:
        return None
    return {
        "provider": "e2b",
        "sdk_version": ver,
        "configured": bool(os.environ.get("E2B_API_KEY", "").strip()),
        "executes": False,
        "note": "status only; sandbox creation needs Hughes key + approval",
    }
