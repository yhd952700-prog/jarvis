"""Python calling contract for the dual-engine skill draft core.

Single-authority split (Hughes dual-engine ruling, 2026-12-19):
- Skill-draft judgement (SKILL.md frontmatter validation rules,
  the seven risk-scan patterns, approve/reject state rules) lives
  ONLY in the TypeScript core ``sidecar/src/skill-draft.ts``,
  ported from Hermes Agent (MIT, Copyright (c) 2025 Nous Research,
  commit f475d8c5e7f7a21dfeaa53317d5c4215e6bcc785,
  tools/skill_manager_tool.py; directory licence: repository root
  LICENSE is MIT and covers tools/, no enterprise/ee paths, no
  upstream root NOTICE at the pinned commit). This module
  deliberately does NOT reimplement any of those rules -- the
  former Python judgement in
  ``src/integrations/hermes/skill_draft.py`` was deleted when this
  contract landed; that module is now the adapter over this client.
- Python owns YAML syntax parsing only (PyYAML, the same YAML
  authority as gateway/skill_import.split_frontmatter): it passes
  the raw name/description shape plus the YAML error class in, and
  mints draft IDs / the content hash after the core validates.
  Shape extraction and identity minting are not judgements.
- If no transport is available the caller must fail closed: the
  adapter raises and ``src.integrations.hermes.skill_draft`` maps
  it to ``SkillDraftCoreError`` (503) -- never a fabricated clean
  scan, valid document or approval, and no Python fallback
  decision path when the core is down.

Space: skill-draft callers (draft chain, install preview, staged
skills) are principal-scoped and carry no real ``space_id``; an
explicitly unbound call uses the existing ``global_legacy`` bucket
(src/ai/runtime_scope.py GLOBAL_SPACE) as its envelope, mirroring
message-pages. A caller with a real Space passes it. The signed
envelope and params space must match, and the TS core refuses a
payload space that disagrees with the envelope. The bucket grants
nothing: visibility was decided by the caller before this core is
invoked.

Transport is injected like the other cores: the persistent sidecar
host supplies IPC method ``skill.draft``; the default client is
supervisor-backed (the one supervised sidecar, shared with the
computer/security/budget/account-email/member-policy/message-pages
cores). ``node_oneshot_transport`` remains an explicit test
transport only.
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
    "parse_skill_markdown", "scan_skill_text", "validate_skill_draft",
    "approve_skill_draft", "reject_skill_draft",
})

CORE_PATH = (
    Path(__file__).resolve().parents[2]
    / "sidecar"
    / "src"
    / "skill-draft.ts"
)


class SkillDraftContractError(ComputerContractError):
    """Contract/transport failure. Fail closed on any of these."""


class SkillDraftRefusalError(SkillDraftContractError):
    """The TS skill draft core refused; ``reason`` is machine-readable."""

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
        raise SkillDraftContractError(
            f"unknown skill draft method: {method}")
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
    message = str(error.get("message") or "skill draft core refused")
    reason = error.get("reason")
    if name == "SkillDraftError" and isinstance(reason, str) and reason:
        raise SkillDraftRefusalError(reason, message)
    raise SkillDraftContractError(f"{name}: {message}")


class SkillDraftClient:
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
                f"skill draft sidecar unavailable: {exc}") from exc
        return unwrap_response(response)


def sidecar_transport(sidecar: Any) -> Transport:
    """Adapt the single sidecar supervisor/client to the envelope:
    IPC ``skill.draft`` with op = skill draft method. A TS
    refusal is mapped back to the envelope; transport failure
    raises and the caller fails closed — never a local decision."""

    def transport(request: dict[str, Any]) -> dict[str, Any]:
        space_id = str(request.get("space_id") or "")
        if not space_id:
            raise SidecarUnavailableError(
                "skill draft op has no IPC envelope without a Space"
            )
        try:
            outcome = sidecar.call(
                "skill.draft",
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
            if match and match.group(1) == "SkillDraftError":
                return {"ok": False, "error": {
                    "name": "SkillDraftError",
                    "reason": match.group(2),
                    "message": match.group(3)}}
            raise SidecarUnavailableError(
                f"skill draft sidecar unavailable: {message}") from exc
        return {"ok": True, "result": outcome["outcome"]}

    return transport


def _supervisor_transport(request: dict[str, Any]) -> dict[str, Any]:
    from src.dual_engine.computer import ensure_default_supervisor

    return sidecar_transport(ensure_default_supervisor())(request)


_default_client: SkillDraftClient | None = None


def default_client() -> SkillDraftClient:
    """Default client on the one supervised sidecar (shared with the
    computer/security/budget/account-email/member-policy/message-pages cores; no second supervisor, no
    one-shot default). Node missing / sidecar down raises and the
    caller reports the check as unknown — never a fabricated
    verdict."""
    global _default_client
    if _default_client is None:
        from src.dual_engine.computer import default_supervisor

        _default_client = SkillDraftClient(
            _supervisor_transport, supervisor=default_supervisor())
    return _default_client


def default_ts_core_path() -> Path:
    override = (
        os.environ.get("JARVIS_DUAL_ENGINE_SKILL_DRAFT_TS_CORE") or ""
    ).strip()
    if override:
        return Path(override)
    return CORE_PATH


def oneshot_client() -> SkillDraftClient:
    """Explicit one-shot test transport against the in-repo TS core."""
    return SkillDraftClient(node_oneshot_transport(default_ts_core_path()))
