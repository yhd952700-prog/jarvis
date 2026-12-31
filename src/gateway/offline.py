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

Dual-engine split (121st A): the offline status *judgement*
(online/degraded mode, real-backend selection with the stub test
double never selected, local/cloud capability availability) lives
ONLY in the TS core ``sidecar/src/offline-status.ts`` (IPC
``offline.status``, global_legacy envelope, fail-closed). This
module is a thin adapter: it extracts typed facts (online
truthiness, per-backend harness id and available truthiness) and
refills probe detail, backend detail, harness tier and checked_at
locally. Core unavailable raises; no online verdict is fabricated.
"""

from __future__ import annotations

from typing import Any, Dict, Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field, StrictInt, field_validator
from src.common import offline_value as _ov

from src.ai.connectivity import get_connectivity_monitor
from src.ai.local_model import (
    LocalModelError,
    get_local_model_harness,
)
from .policy import require_human_principal

router = APIRouter(prefix="/v1/offline", tags=["offline"])

_monitor = None


def _get_monitor():
    global _monitor
    if _monitor is None:
        _monitor = get_connectivity_monitor()
    return _monitor


def _status_payload(probe: Dict[str, Any]) -> Dict[str, Any]:
    """Offline status payload; judgement in the TS core (121st A).

    Python keeps the probe/harness IO and refills detail text;
    mode, backend selection and capability availability are the
    TS core's verdict. Core unavailable fails closed (raises).
    """
    from src.dual_engine.offline_status import GLOBAL_SPACE, judge

    probe = _ov.clean_probe(probe)
    harness = get_local_model_harness()
    backends = _ov.clean_backends(harness.available_backends())
    plan = judge(
        "status",
        GLOBAL_SPACE,
        {
            "online": probe["online"],
            "backends": [
                {
                    "backend": backend["backend"],
                    "available": backend["available"],
                }
                for backend in backends
            ],
        },
    )
    selected_index = plan["selected_index"]
    local_model = (
        backends[selected_index]
        if isinstance(selected_index, int)
        and not isinstance(selected_index, bool)
        and 0 <= selected_index < len(backends) else None
    )
    local_capabilities = []
    for cap in plan["local_capabilities"]:
        if cap["name"] == "local_model":
            local_capabilities.append(
                {
                    "name": "local_model",
                    "available": cap["available"],
                    "tier": harness.status()["tier"],
                    "detail": (local_model or {}).get(
                        "detail", "no local model backend"),
                }
            )
        elif cap["name"] == "local_files":
            local_capabilities.append(
                {"name": "local_files", "available": cap["available"],
                 "detail": "local files and vault stay usable offline"}
            )
        elif cap["name"] == "local_scheduler":
            local_capabilities.append(
                {"name": "local_scheduler",
                 "available": cap["available"],
                 "detail": "local routines keep running offline"}
            )
    cloud_capabilities = []
    for cap in plan["cloud_capabilities"]:
        if cap["available"]:
            cloud_capabilities.append(
                {"name": cap["name"], "available": True,
                 "detail": "reachable"}
            )
        else:
            cloud_capabilities.append(
                {
                    "name": cap["name"],
                    "available": False,
                    "reason": (
                        "offline: network probe failed "
                        f"({probe.get('detail', 'unreachable')}); "
                        "cloud capability is unavailable, not queued as if online"
                    ),
                }
            )
    return {
        "mode": plan["mode"],
        "online": plan["online"],
        "probe": probe,
        "local_capabilities": local_capabilities,
        "cloud_capabilities": cloud_capabilities,
        "checked_at": probe.get("checked_at"),
    }


class LocalGenerateRequest(BaseModel):
    """One local-model Q&A."""

    model_config = ConfigDict(extra="forbid")

    prompt: str = Field(..., min_length=1, max_length=4000)
    backend: Optional[str] = Field(
        default=None,
        description="llama_cpp / ollama / stub (stub is a labelled test double)",
    )
    max_tokens: StrictInt = Field(default=128, ge=1, le=1024)

    @field_validator("prompt")
    @classmethod
    def _prompt(cls, value: Any) -> str:
        judged = _ov.prompt_or_none(value)
        if judged is None:
            raise ValueError("prompt must be non-blank text up to 4000 chars")
        return judged

    @field_validator("backend")
    @classmethod
    def _backend(cls, value: Any) -> Optional[str]:
        if value is None:
            return None
        judged = _ov.backend_or_none(value)
        if judged is None:
            raise ValueError("unknown local backend")
        return judged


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
