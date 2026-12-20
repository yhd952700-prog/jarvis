"""Python calling contract for the dual-engine skill package core.

Single-authority split (Hughes dual-engine ruling, 2026-12-19):
- Skill-package install-plan judgement (entry path normalization,
  Windows reserved/unsafe names, suffix whitelist/blocklist,
  entry/per-file/total limits, duplicate/clash refusal, single-file
  and upload classification) lives ONLY in the TypeScript core
  ``sidecar/src/skill-package-plan.ts``, ported from OpenMausBot
  (Apache-2.0, Copyright 2026 Milind Soni and OpenMausBot
  contributors, commit a6a2b8b4fdf373ea6032f90d59f5c62b00feaa11,
  electron/skill-folder-plan.mjs; directory licence: root LICENSE
  Apache-2.0, LICENSING.md states everything outside enterprise/
  is Apache-2.0 -- enterprise/ never read or used -- root NOTICE
  covers the tree). This module deliberately does NOT reimplement
  any of those rules -- the former Python judgement in
  ``src/gateway/skill_install.py`` was deleted when this contract
  landed; that module is now the adapter over this client.
- Python owns archive/directory reading, filesystem link checks,
  extraction and streaming byte counters only. It passes an entry
  skeleton (raw name, kind, declared size) in and enforces the
  limits the TS plan returns while writing, so a lying zip header
  is caught by actual streamed bytes. Counting is enforcement,
  not a second judgement.
- If no transport is available the caller must fail closed: the
  adapter raises and ``src.gateway.skill_install`` maps it to
  ``SkillPackageCoreError`` (503) -- never a fabricated plan and
  no Python fallback decision path when the core is down.

Space: skill-install callers are principal-scoped and carry no
real ``space_id``; an explicitly unbound call uses the existing
``global_legacy`` bucket (src/ai/runtime_scope.py GLOBAL_SPACE)
as its envelope, mirroring skill-draft. A caller with a real
Space passes it. The signed envelope and params space must match,
and the TS core refuses a payload space that disagrees with the
envelope. The bucket grants nothing.

Transport is injected like the other cores: the persistent sidecar
host supplies IPC method ``skill.package``; the default client is
supervisor-backed (the one supervised sidecar, shared with the
computer/security/budget/account-email/member-policy/
message-pages/skill-draft cores). ``node_oneshot_transport``
remains an explicit test transport only.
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

METHODS = frozenset({
    "package_limits", "plan_package_entries", "plan_single_file",
    "classify_upload",
})

CORE_PATH = (
    Path(__file__).resolve().parents[2]
    / "sidecar"
    / "src"
    / "skill-package-plan.ts"
)


class SkillPackageContractError(ComputerContractError):
    """Contract/transport failure. Fail closed on any of these."""


class SkillPackageRefusalError(SkillPackageContractError):
    """The TS skill package core refused; ``reason`` is machine-readable."""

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
        raise SkillPackageContractError(
            f"unknown skill package method: {method}")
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
    message = str(error.get("message") or "skill package core refused")
    reason = error.get("reason")
    if name == "SkillPackageError" and isinstance(reason, str) and reason:
        raise SkillPackageRefusalError(reason, message)
    raise SkillPackageContractError(f"{name}: {message}")


class SkillPackageClient:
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
                f"skill package sidecar unavailable: {exc}") from exc
        return unwrap_response(response)


def sidecar_transport(sidecar: Any) -> Transport:
    """Adapt the single sidecar supervisor/client to the envelope:
    IPC ``skill.package`` with op = skill package method. A TS
    refusal is mapped back to the envelope; transport failure
    raises and the caller fails closed — never a local decision."""

    def transport(request: dict[str, Any]) -> dict[str, Any]:
        space_id = str(request.get("space_id") or "")
        if not space_id:
            raise SidecarUnavailableError(
                "skill package op has no IPC envelope without a Space"
            )
        try:
            outcome = sidecar.call(
                "skill.package",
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
            if match and match.group(1) == "SkillPackageError":
                return {"ok": False, "error": {
                    "name": "SkillPackageError",
                    "reason": match.group(2),
                    "message": match.group(3)}}
            raise SidecarUnavailableError(
                f"skill package sidecar unavailable: {message}") from exc
        return {"ok": True, "result": outcome["outcome"]}

    return transport


def _supervisor_transport(request: dict[str, Any]) -> dict[str, Any]:
    from src.dual_engine.computer import ensure_default_supervisor

    return sidecar_transport(ensure_default_supervisor())(request)


_default_client: SkillPackageClient | None = None


def default_client() -> SkillPackageClient:
    """Default client on the one supervised sidecar (shared with the
    computer/security/budget/account-email/member-policy/
    message-pages/skill-draft cores; no second supervisor, no
    one-shot default). Node missing / sidecar down raises and the
    caller refuses the install — never a fabricated plan."""
    global _default_client
    if _default_client is None:
        from src.dual_engine.computer import default_supervisor

        _default_client = SkillPackageClient(
            _supervisor_transport, supervisor=default_supervisor())
    return _default_client


def default_ts_core_path() -> Path:
    override = (
        os.environ.get("JARVIS_DUAL_ENGINE_SKILL_PACKAGE_TS_CORE") or ""
    ).strip()
    if override:
        return Path(override)
    return CORE_PATH


def oneshot_client() -> SkillPackageClient:
    """Explicit one-shot test transport against the in-repo TS core."""
    return SkillPackageClient(node_oneshot_transport(default_ts_core_path()))
