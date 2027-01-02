"""Hindsight single exit (Hughes 2027-01-01 batch 12, memory faces).

hindsight-client 1.4.1 (MIT, Copyright (c) 2025 Vectorize AI,
Inc., LICENSE read verbatim from the official wheel) is the
retain/recall/reflect client. Memory division ruling: the
Hindsight server is a full memory system (Postgres+pgvector+LLM);
bundling or default-enabling it would create a second memory
truth beside kernels/memory, so Jarvis ships the official client
only, default off, and never retains/recalls/reflects on its own.
mem0 owns knowledge-layer extraction/recall and graphiti owns the
temporal fact graph under the memory kernel.

This exit reports status and, on explicit request, probes the
owner-configured server's /version endpoint through the official
client (get_version only: no memory written or read, API key read
from the environment and never echoed). Unconfigured is honest
not-configured, never a fake pass. A real Hindsight server with
retain/recall/reflect stays NOT_VERIFIED until the owner runs one
and approves connecting it.
"""
from __future__ import annotations

import contextlib
import importlib.util
import os
from typing import Any

__all__ = ["PINNED_VERSION", "BASE_URL_ENV", "hindsight_status",
           "probe_hindsight"]

PINNED_VERSION = "1.4.1"
PACKAGE = "hindsight-client"
BASE_URL_ENV = "JARVIS_HINDSIGHT_BASE_URL"
API_KEY_ENV = "JARVIS_HINDSIGHT_API_KEY"


def _installed() -> bool:
    try:
        return importlib.util.find_spec(
            "hindsight_client") is not None
    except (ImportError, ValueError):
        return False


def hindsight_status() -> dict[str, Any]:
    return {
        "provider": "hindsight",
        "package": PACKAGE,
        "pinned_version": PINNED_VERSION,
        "licence": "MIT",
        "installed": _installed(),
        "client_only": True,
        "server_bundled": False,
        "default_enabled": False,
        "server_configured": bool(os.environ.get(BASE_URL_ENV)),
        "api_key_configured": bool(os.environ.get(API_KEY_ENV)),
        "division": "retain/recall/reflect client only, default "
                    "off; kernels/memory stays sole authority, "
                    "mem0 extraction/recall, graphiti temporal "
                    "fact graph",
        "note": "status exit; input probe in hindsight-check "
                "calls get_version on the owner-configured "
                "server only (no memory read or written); real "
                "server retain/recall/reflect is NOT_VERIFIED",
    }


def probe_hindsight(base_url: str | None = None,
                    timeout: float = 10.0) -> dict[str, Any]:
    """Official-client /version probe; no memory operation."""
    base: dict[str, Any] = {
        "provider": "hindsight",
        "package": PACKAGE,
        "pinned_version": PINNED_VERSION,
        "memory_operation": False,
    }
    url = base_url or os.environ.get(BASE_URL_ENV, "")
    if not url:
        return {**base, "available": _installed(),
                "passed": False, "configured": False,
                "reason": "no Hindsight server configured "
                          f"({BASE_URL_ENV} unset); client-only, "
                          "default off"}
    if not _installed():
        return {**base, "available": False, "passed": False,
                "configured": True,
                "reason": "hindsight-client not installed in "
                          "this environment"}
    from hindsight_client import Hindsight

    client = Hindsight(
        base_url=url,
        api_key=os.environ.get(API_KEY_ENV) or None,
        timeout=timeout)
    try:
        version = client.get_version()
    except Exception as exc:  # noqa: BLE001 - honest failure
        return {**base, "available": True, "passed": False,
                "configured": True,
                "reason": f"get_version failed: "
                          f"{type(exc).__name__}"}
    finally:
        with contextlib.suppress(Exception):
            client.close()
    features = version.features
    return {**base, "available": True, "passed": True,
            "configured": True,
            "api_version": version.api_version,
            "features": {
                "observations": bool(features.observations),
                "mcp": bool(features.mcp),
                "worker": bool(features.worker),
            }}
