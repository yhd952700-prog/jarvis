"""Langfuse SDK single exit (Hughes 2026-12-30 voice/doc/obs/sandbox batch).

langfuse Python SDK 5.4.0 (MIT, Copyright (c) 2022 Finto
Technologies; LICENSE original read in wheel dist-info) is the sole
authority for Langfuse access in Jarvis. Callers must not import
langfuse elsewhere. This exit never sends data and never echoes
keys: status only. The Langfuse server and its ee/ enterprise code
are NOT taken; OpenTelemetry remains the sole tracing authority and
Opik the sole LLM-evaluation authority, so no second tracing
authority is created. Wiring a real exporter needs Hughes's own
Langfuse host + keys and is not done in this batch (owed, stated).
"""
from __future__ import annotations

import os
from typing import Any, Dict, Optional

__all__ = ["langfuse_status"]


def langfuse_status() -> Optional[Dict[str, Any]]:
    try:
        import langfuse  # noqa: F401
        from importlib.metadata import version
        ver = version("langfuse")
    except Exception:
        return None
    configured = bool(
        os.environ.get("LANGFUSE_PUBLIC_KEY", "").strip()
        and os.environ.get("LANGFUSE_SECRET_KEY", "").strip()
    )
    return {
        "provider": "langfuse",
        "sdk_version": ver,
        "configured": configured,
        "sends_data": False,
        "ee": False,
        "note": "status only; exporter needs Hughes host + keys, "
                "server/ee not taken, OTel stays sole tracing authority",
    }
