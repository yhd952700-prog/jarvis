"""Offline capability groundwork (FULLMARKS Step2 E15).

HTTP face for the degraded mode defined in ``src.ai.connectivity`` and
the local-model harness in ``src.ai.local_model``:

* ``GET  /v1/offline/status`` — current mode (``online`` / ``degraded``),
  with local capabilities listed as available and cloud capabilities
  explicitly marked unavailable while degraded. The product never
  claims to be online when the probe says otherwise.
* ``POST /v1/offline/probe`` — force a fresh probe (recovery is
  automatic too: the monitor re-probes once its cache goes stale).
* ``GET  /v1/offline/local-models`` — local-model backend availability.
* ``POST /v1/offline/local-models/generate`` — one local Q&A through
  the harness. No real backend -> 503 with an honest reason; the stub
  test double is only used when explicitly requested as ``backend:
  "stub"`` and is labelled as such in the response.

Human principal required (mounted with the gateway's human gate, same
as the plugins face). No new account system, no fake-online behaviour.
"""

from __future__ import annotations

from typing import Any, Dict, Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from src.ai.connectivity import get_connectivity_monitor
from src.ai.local_model import (
    LocalModelError,
    get_local_model_harness,
)
from .policy import require_human_principal

router = APIRouter(prefix="/v1/offline", tags=["offline"])

_LOCAL_CAPABILITIES = ("local_model", "local_files", "local_scheduler")
_CLOUD_CAPABILITIES = ("cloud_models", "web_search", "cloud_sync")

_monitor = None


def _get_monitor():
    global _monitor
    if _monitor is None:
        _monitor = get_connectivity_monitor()
    return _monitor


def _status_payload(probe: Dict[str, Any]) -> Dict[str, Any]:
    online = bool(probe.get("online"))
    mode = "online" if online else "degraded"
    harness = get_local_model_harness()
    real_backends = [b for b in harness.available_backends()
                     if b["backend"] != "stub"]
    local_model = next((b for b in real_backends if b["available"]),
                       real_backends[0] if real_backends else None)
    local_capabilities = [
        {
            "name": "local_model",
            "available": bool(local_model and local_model["available"]),
            "tier": harness.status()["tier"],
            "detail": (local_model or {}).get("detail", "no local model backend"),
        },
        {"name": "local_files", "available": True,
         "detail": "local files and vault stay usable offline"},
        {"name": "local_scheduler", "available": True,
         "detail": "local routines keep running offline"},
    ]
    cloud_capabilities = []
    for name in _CLOUD_CAPABILITIES:
        if online:
            cloud_capabilities.append(
                {"name": name, "available": True, "detail": "reachable"}
            )
        else:
            cloud_capabilities.append(
                {
                    "name": name,
                    "available": False,
                    "reason": (
                        "offline: network probe failed "
                        f"({probe.get('detail', 'unreachable')}); "
                        "cloud capability is unavailable, not queued as if online"
                    ),
                }
            )
    return {
        "mode": mode,
        "online": online,
        "probe": probe,
        "local_capabilities": local_capabilities,
        "cloud_capabilities": cloud_capabilities,
        "checked_at": probe.get("checked_at"),
    }


class LocalGenerateRequest(BaseModel):
    """One local-model Q&A."""

    prompt: str = Field(..., min_length=1, max_length=4000)
    backend: Optional[str] = Field(
        default=None,
        description="llama_cpp / ollama / stub (stub is a labelled test double)",
    )
    max_tokens: int = Field(default=128, ge=1, le=1024)


@router.get("/status")
def offline_status(
    principal: str = Depends(require_human_principal),
) -> Dict[str, Any]:
    """Current mode; re-probes automatically when the cache goes stale."""
    return _status_payload(_get_monitor().status())


@router.post("/probe")
def offline_probe(
    principal: str = Depends(require_human_principal),
) -> Dict[str, Any]:
    """Force a fresh probe (recovery path is automatic too)."""
    return _status_payload(_get_monitor().status(force=True))


@router.get("/local-models")
def local_models(
    principal: str = Depends(require_human_principal),
) -> Dict[str, Any]:
    """Local-model backend availability (honest per-backend reasons)."""
    return get_local_model_harness().status()


@router.post("/local-models/generate")
def local_generate(
    body: LocalGenerateRequest,
    principal: str = Depends(require_human_principal),
) -> Dict[str, Any]:
    """One local Q&A. No real backend -> 503, never a fake answer."""
    try:
        return get_local_model_harness().generate(
            body.prompt, backend=body.backend, max_tokens=body.max_tokens
        )
    except LocalModelError as exc:
        raise HTTPException(
            status_code=503,
            detail={"code": exc.code, "message": str(exc)},
        ) from exc


__all__ = ["router"]
