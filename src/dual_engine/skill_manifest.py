"""Python calling contract for the dual-engine skill manifest core.

Single-authority split (Hughes dual-engine ruling, 2026-12-19):
- Skill permission-manifest judgement (canonical vocabulary
  check, files/accounts/network access-alias mapping,
  file-path and network-host rejection order, dedupe + sort,
  high-risk requires_approval subset, stored declared legacy
  ordering, install-time approval gate) lives ONLY in the
  TypeScript core ``sidecar/src/skill-manifest.ts``,
  validator judgement form after Paperclip (MIT, commit
  76e93e69032b5e95ea6023fbfba7c8f02b5ffb77,
  packages/shared/src/validators/*; packages/shared
  package.json license=MIT, root LICENSE MIT, no
  enterprise/ee/AGPL/BSL/SSPL paths). This module
  deliberately does NOT reimplement any of those rules --
  the former Python judgement in
  ``src/gateway/skill_manifest.py`` was deleted when this
  contract landed; that module is now the adapter over this
  client (declaration document, file paths, account
  providers and network hosts stay Python single truth;
  only typed facts cross IPC -- declared permission
  vocabulary strings, access categories, path
  absolute/dotdot facts, host scheme/slash/at/space facts,
  declared-row identity indices and sort ranks, requires
  count and confirmed boolean; detail rows, labels and
  error messages refill locally). Structural schema
  validation stays with the mature jsonschema library in
  the adapter; the permission vocabulary mirrors
  permission_center CATEGORIES in the TS core, pinned equal
  by tests.
- If no transport is available the caller must fail
  closed with RuntimeError instead of fabricating a
  manifest or the unverified-legacy fallback; no Python
  fallback decision path runs when the core is down.

Space: this module has no Space binding, so calls travel
under the ``global_legacy`` bucket. The signed envelope
and params space must match, and the TS core refuses a
payload ``space_id`` / ``skill_manifest_space_id`` that
disagrees.

Transport is injected like the other cores: the
persistent sidecar host supplies IPC method
``skill.manifest``; the default client is
supervisor-backed (the one supervised sidecar).
``node_oneshot_transport`` remains an explicit test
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

METHODS = frozenset({"normalize", "declared", "approval"})

CORE_PATH = (
    Path(__file__).resolve().parents[2]
    / "sidecar"
    / "src"
    / "skill-manifest.ts"
)


class SkillManifestContractError(ComputerContractError):
    """Contract/transport failure. Fail closed on any of these."""


class SkillManifestRefusalError(SkillManifestContractError):
    """The TS skill manifest core refused; ``reason`` is readable."""

    def __init__(self, reason: str, message: str):
        from src.common.manifest_value import wrapper_text
        self.reason = wrapper_text(reason, "refused")
        super().__init__(wrapper_text(message, self.reason))


def envelope_space_id(space_id: Any) -> str:
    """Envelope Space: explicit real space, else global; garbage refuses.

    A container space must never repr-ride into the envelope nor
    silently widen to the global bucket (skill-manifest-check).
    """
    from src.common.manifest_value import wrapper_space
    space = wrapper_space(space_id, GLOBAL_SPACE)
    if space is None:
        raise SkillManifestContractError(
            "skill manifest space must be real text")
    return space


def build_request(
    method: str,
    space_id: str,
    params: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Structural contract validation only; semantics are the TS core's."""
    from src.common.manifest_value import wrapper_method, wrapper_params
    judged_method = wrapper_method(method, METHODS)
    if judged_method is None:
        raise SkillManifestContractError(
            "unknown skill manifest method")
    judged_params = wrapper_params(params)
    if judged_params is None:
        raise SkillManifestContractError(
            "skill manifest params must be a mapping")
    return {
        "method": judged_method,
        "space_id": require_space_id(envelope_space_id(space_id)),
        "params": judged_params,
    }


def unwrap_response(response: Mapping[str, Any]) -> Any:
    from src.common.manifest_value import wrapper_error_parts
    parts = wrapper_error_parts(response)
    if parts is None:
        return response.get("result")  # type: ignore[union-attr]
    name, message, reason = parts
    if name == "SkillManifestCoreError" and reason:
        raise SkillManifestRefusalError(reason, message)
    raise SkillManifestContractError(f"{name}: {message}")


class SkillManifestClient:
    """Typed-ish facade over the contract; every call is one dispatch."""

    def __init__(self, transport: Transport, *, supervisor: Any = None):
        self._transport = transport
        self.supervisor = supervisor

    def call(
        self, method: str, space_id: str,
        params: Mapping[str, Any] | None = None,
    ) -> Any:
        request = build_request(method, space_id, params)
        try:
            response = self._transport(request)
        except ComputerContractError:
            raise
        except Exception as exc:  # transport boundary: fail closed, typed
            from src.common.manifest_value import wrapper_exc_label
            raise SidecarUnavailableError(
                "skill manifest sidecar unavailable: "
                f"{wrapper_exc_label(exc)}") from exc
        return unwrap_response(response)


def sidecar_transport(sidecar: Any) -> Transport:
    """Adapt the single sidecar supervisor/client to the envelope:
    IPC ``skill.manifest`` with op = judgement method (normalize/declared/approval).
    A TS refusal is mapped back to the envelope; transport
    failure raises and the caller fails closed — never a local
    decision."""

    def transport(request: dict[str, Any]) -> dict[str, Any]:
        from src.common.manifest_value import (
            wrapper_exc_label,
            wrapper_method,
            wrapper_outcome,
            wrapper_params,
            wrapper_space,
        )
        if not isinstance(request, Mapping):
            raise SidecarUnavailableError(
                "skill manifest op request must be a mapping")
        space_id = wrapper_space(request.get("space_id"), "")
        method = wrapper_method(request.get("method"), METHODS)
        payload = wrapper_params(request.get("params"))
        if not space_id or method is None or payload is None:
            raise SidecarUnavailableError(
                "skill manifest op has no IPC envelope without a "
                "real Space, method and mapping params"
            )
        try:
            outcome = sidecar.call(
                "skill.manifest",
                {
                    "space_id": space_id,
                    "op": method,
                    "payload": payload,
                },
                space_id=space_id,
            )
        except Exception as exc:  # map typed refusal back to envelope
            message = wrapper_exc_label(exc)
            match = re.match(r"^(\w+)(?:\[([^\]]+)\])?: (.*)$", message, re.S)
            if match and match.group(1) == "SkillManifestCoreError":
                return {"ok": False, "error": {
                    "name": "SkillManifestCoreError",
                    "reason": match.group(2),
                    "message": match.group(3)}}
            raise SidecarUnavailableError(
                f"skill manifest sidecar unavailable: {message}") from exc
        present, result = wrapper_outcome(outcome)
        if not present:
            raise SidecarUnavailableError(
                "skill manifest sidecar returned no outcome")
        return {"ok": True, "result": result}

    return transport


def _supervisor_transport(request: dict[str, Any]) -> dict[str, Any]:
    from src.dual_engine.computer import ensure_default_supervisor

    return sidecar_transport(ensure_default_supervisor())(request)


_default_client: SkillManifestClient | None = None


def default_client() -> SkillManifestClient:
    """Default client on the one supervised sidecar (shared with the
    other dual-engine cores; no second supervisor, no one-shot
    default). Node missing / sidecar down raises and the
    call fails loudly -- never a fabricated verdict."""
    global _default_client
    if _default_client is None:
        from src.dual_engine.computer import default_supervisor

        _default_client = SkillManifestClient(
            _supervisor_transport, supervisor=default_supervisor())
    return _default_client


def default_ts_core_path() -> Path:
    override = (
        os.environ.get("JARVIS_DUAL_ENGINE_SKILL_MANIFEST_TS_CORE")
        or ""
    ).strip()
    if override:
        return Path(override)
    return CORE_PATH


def oneshot_client() -> SkillManifestClient:
    """Explicit one-shot test transport against the in-repo TS core."""
    return SkillManifestClient(
        node_oneshot_transport(default_ts_core_path()))
