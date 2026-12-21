"""Python calling contract for the dual-engine layout ratios core.

Single-authority split (Hughes dual-engine ruling, 2026-12-19):
- Three-zone shell layout judgement (feature-flag wordlist,
  roster-width clamp, mobile/desktop resolution with the panel
  leaving the inline row first and the roster collapsing second
  before chat is squeezed below its floor, contract constants)
  lives ONLY in the TypeScript core
  ``sidecar/src/layout-ratios.ts``, design/contract port after
  Rakazo (Apache-2.0, commit
  1cf4ae3349e602973d8212eb30edb941a26698b3,
  apps/web/src/pages/Shell.tsx, shell/chat/chat-column.tsx,
  pages/shell/resizable-side-panel.tsx as registered in
  src/integrations/rakazo/SBOM-rakazo.json; covered by the
  repository root LICENSE and NOTICE, no enterprise/ee/AGPL/
  BSL/SSPL paths). This module deliberately does NOT reimplement
  any of those rules -- the former Python judgement in
  ``src/integrations/rakazo/layout_ratios.py`` was deleted when
  this contract landed; that module is now the adapter over this
  client (env reading, the HTTP surface and rendering stay
  Python single truth; only typed facts -- the flag value as a
  code-point sequence, widths as decimal-string int facts with
  a kind tag, truthiness booleans -- cross IPC, never employee/
  session state, user text or a credential).
- If no transport is available the caller must fail closed:
  the call raises and no Python fallback decision path runs
  when the core is down -- no layout verdict is fabricated.

Space: layout judgement is process-global judgement over
already-read facts with no Space of its own, so calls travel
under the ``global_legacy`` envelope bucket. The signed
envelope and params space must match, and the TS core refuses
a payload ``space_id`` / ``layout_ratios_space_id`` that
disagrees.

Transport is injected like the other cores: the persistent
sidecar host supplies IPC method ``layout.ratios``; the default
client is supervisor-backed (the one supervised sidecar).
``node_oneshot_transport`` remains an explicit test transport
only.
"""
from __future__ import annotations

import os
import re
from collections.abc import Mapping
from pathlib import Path
from typing import Any

from .computer import (
    ComputerContractError,
    SidecarUnavailableError,
    Transport,
    node_oneshot_transport,
    require_space_id,
)

#: Envelope bucket for explicitly unbound calls; mirrors
#: src.ai.runtime_scope.GLOBAL_SPACE without importing the AI layer.
GLOBAL_SPACE = "global_legacy"

METHODS = frozenset({"enabled", "clamp", "resolve", "config"})

CORE_PATH = (
    Path(__file__).resolve().parents[2]
    / "sidecar"
    / "src"
    / "layout-ratios.ts"
)


class LayoutRatiosContractError(ComputerContractError):
    """Contract/transport failure. Fail closed on any of these."""


class LayoutRatiosRefusalError(LayoutRatiosContractError):
    """The TS layout ratios core refused; ``reason`` is readable."""

    def __init__(self, reason: str, message: str):
        self.reason = reason
        super().__init__(message or reason)


def envelope_space_id(space_id: Any) -> str:
    """Envelope Space for a call: explicit space, else global bucket."""
    space = str(space_id or "").strip()
    return space or GLOBAL_SPACE


def build_request(
    method: str,
    space_id: str,
    params: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Structural contract validation only; semantics are the TS core's."""
    if method not in METHODS:
        raise LayoutRatiosContractError(
            f"unknown layout ratios method: {method}")
    return {
        "method": method,
        "space_id": require_space_id(space_id),
        "params": dict(params or {}),
    }


def unwrap_response(response: Mapping[str, Any]) -> Any:
    if response.get("ok") is True:
        return response.get("result")
    error = response.get("error") or {}
    name = str(error.get("name") or "Error")
    message = str(error.get("message") or "layout ratios core refused")
    reason = error.get("reason")
    if name == "LayoutRatiosCoreError" and isinstance(reason, str) and reason:
        raise LayoutRatiosRefusalError(reason, message)
    raise LayoutRatiosContractError(f"{name}: {message}")


class LayoutRatiosClient:
    """Typed-ish facade over the contract; every call is one dispatch."""

    def __init__(self, transport: Transport, *, supervisor: Any = None):
        self._transport = transport
        self.supervisor = supervisor

    def call(
        self, method: str, space_id: str, params: Mapping[str, Any] | None = None
    ) -> Any:
        request = build_request(method, space_id, params)
        try:
            response = self._transport(request)
        except ComputerContractError:
            raise
        except Exception as exc:  # transport boundary: fail closed, typed
            raise SidecarUnavailableError(
                f"layout ratios sidecar unavailable: {exc}") from exc
        return unwrap_response(response)


def sidecar_transport(sidecar: Any) -> Transport:
    """Adapt the single sidecar supervisor/client to the envelope:
    IPC ``layout.ratios`` with op = judgement method.
    A TS refusal is mapped back to the envelope; transport
    failure raises and the caller fails closed — never a local
    decision."""

    def transport(request: dict[str, Any]) -> dict[str, Any]:
        space_id = str(request.get("space_id") or "")
        if not space_id:
            raise SidecarUnavailableError(
                "layout ratios op has no IPC envelope without a Space"
            )
        try:
            outcome = sidecar.call(
                "layout.ratios",
                {
                    "space_id": space_id,
                    "op": request["method"],
                    "payload": dict(request.get("params") or {}),
                },
                space_id=space_id,
            )
        except Exception as exc:  # map typed refusal back to envelope
            message = str(getattr(exc, "message", exc))
            match = re.match(r"^(\w+)(?:\[([^\]]+)\])?: (.*)$", message, re.S)
            if match and match.group(1) == "LayoutRatiosCoreError":
                return {"ok": False, "error": {
                    "name": "LayoutRatiosCoreError",
                    "reason": match.group(2),
                    "message": match.group(3)}}
            raise SidecarUnavailableError(
                f"layout ratios sidecar unavailable: {message}") from exc
        return {"ok": True, "result": outcome["outcome"]}

    return transport


def _supervisor_transport(request: dict[str, Any]) -> dict[str, Any]:
    from src.dual_engine.computer import ensure_default_supervisor

    return sidecar_transport(ensure_default_supervisor())(request)


_default_client: LayoutRatiosClient | None = None


def default_client() -> LayoutRatiosClient:
    """Default client on the one supervised sidecar (shared with the
    other dual-engine cores; no second supervisor, no one-shot
    default). Node missing / sidecar down raises and the
    call fails loudly -- never a fabricated verdict."""
    global _default_client
    if _default_client is None:
        from src.dual_engine.computer import default_supervisor

        _default_client = LayoutRatiosClient(
            _supervisor_transport, supervisor=default_supervisor())
    return _default_client


def default_ts_core_path() -> Path:
    override = (
        os.environ.get("JARVIS_DUAL_ENGINE_LAYOUT_RATIOS_TS_CORE") or ""
    ).strip()
    if override:
        return Path(override)
    return CORE_PATH


def oneshot_client() -> LayoutRatiosClient:
    """Explicit one-shot test transport against the in-repo TS core."""
    return LayoutRatiosClient(node_oneshot_transport(default_ts_core_path()))
