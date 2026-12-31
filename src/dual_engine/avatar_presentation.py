"""Python calling contract for the dual-engine avatar presentation core.

Single-authority split (Hughes dual-engine ruling, 2026-12-19):
- Avatar presentation judgement (the 14-mascot x 13-state badge /
  animation / reduced-motion mapping, the collaborating activity
  badge and which detail fields surface per state) lives ONLY in
  the TypeScript core ``sidecar/src/avatar-presentation.ts``,
  validator judgement form after Paperclip (MIT, commit
  76e93e69032b5e95ea6023fbfba7c8f02b5ffb77,
  packages/shared/src/validators/*; packages/shared/package.json
  declares MIT, covered by the repository root LICENSE (MIT), no
  upstream root NOTICE, no enterprise/ee/AGPL/BSL/SSPL paths).
  This module deliberately does NOT reimplement any of those
  rules -- the former Python judgement in
  ``src/avatar_state/presentation.py`` was deleted when this
  contract landed; that module is now the adapter over this
  client (avatar identity, the state engine, STATE_LABELS_ZH as
  the one label authority and the detail values stay Python
  single truth; only mascot index, state enum and the
  collaborating boolean cross IPC, batched, never an avatar_id,
  never a bot id, never a waiting prompt / blocked reason /
  waiting-on name).
- If no transport is available the caller must fail closed: the
  call raises and no Python fallback decision path runs when the
  core is down -- no presentation is fabricated.

Space: presentation callers are global judgements with no Space
of their own, so calls travel under the existing
``global_legacy`` bucket, mirroring the other judgement
cores. The signed envelope and params space must match, and
the TS core refuses a payload ``space_id`` /
``avatar_presentation_space_id`` that disagrees. The bucket
grants nothing.

Transport is injected like the other cores: the persistent
sidecar host supplies IPC method ``avatar.presentation``; the
default client is supervisor-backed (the one supervised
sidecar). ``node_oneshot_transport`` remains an explicit test
transport only.
"""
from __future__ import annotations

import os
import re
from collections.abc import Mapping
from pathlib import Path
from typing import Any

from src.common.mascot_value import (
    avatar_error_parts,
    judged_avatar_method,
    judged_avatar_params,
    judged_avatar_space,
)

from .computer import (
    ComputerContractError,
    MissingSpaceError,
    SidecarUnavailableError,
    Transport,
    node_oneshot_transport,
)

#: Envelope bucket for explicitly unbound calls; mirrors
#: src.ai.runtime_scope.GLOBAL_SPACE without importing the AI layer.
GLOBAL_SPACE = "global_legacy"

METHODS = frozenset({"present"})

CORE_PATH = (
    Path(__file__).resolve().parents[2]
    / "sidecar"
    / "src"
    / "avatar-presentation.ts"
)


class AvatarPresentationContractError(ComputerContractError):
    """Contract/transport failure. Fail closed on any of these."""


class AvatarPresentationRefusalError(AvatarPresentationContractError):
    """The TS avatar presentation core refused; ``reason`` is readable."""

    def __init__(self, reason: str, message: str):
        self.reason = reason
        super().__init__(message or reason)


def envelope_space_id(space_id: Any) -> str:
    """Envelope Space: explicit space, else global bucket.

    avatar-check 2026-12-27: container space stringified
    (secret included) into the envelope; garbage reads
    the global bucket, never repr.
    """
    return judged_avatar_space(space_id) or GLOBAL_SPACE


def build_request(
    method: str,
    space_id: str,
    params: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Structural contract validation only; semantics are the TS core's.

    avatar-check 2026-12-27: unhashable method crashed,
    unknown method echoed, bare params crashed, secret
    params rode, 100k space accepted. All judged fail-closed.
    """
    judged_method = judged_avatar_method(method, METHODS)
    if judged_method is None:
        raise AvatarPresentationContractError("unknown avatar presentation method")
    judged_space = judged_avatar_space(space_id)
    if judged_space is None:
        raise MissingSpaceError("space_id is required")
    judged_params = judged_avatar_params(params)
    if judged_params is None:
        raise AvatarPresentationContractError("avatar presentation params must be a mapping")
    return {"method": judged_method, "space_id": judged_space,
            "params": judged_params}


def unwrap_response(response: Mapping[str, Any]) -> Any:
    if not isinstance(response, Mapping):
        raise AvatarPresentationContractError("avatar presentation core refused: malformed response")
    if response.get("ok") is True:
        return response.get("result")
    parts = avatar_error_parts(response.get("error"), "avatar presentation")
    if parts["name"] == "AvatarPresentationCoreError" and parts["reason"]:
        raise AvatarPresentationRefusalError(parts["reason"], parts["message"])
    raise AvatarPresentationContractError(f"{parts['name']}: {parts['message']}")


class AvatarPresentationClient:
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
                "avatar presentation sidecar unavailable: "
                f"{type(exc).__name__}") from exc
        return unwrap_response(response)


def sidecar_transport(sidecar: Any) -> Transport:
    """Adapt the single sidecar supervisor/client to the envelope:
    IPC ``avatar.presentation`` with op = planning method.
    A TS refusal is mapped back to the envelope; transport
    failure raises and the caller fails closed — never a local
    decision."""

    def transport(request: dict[str, Any]) -> dict[str, Any]:
        # avatar-check 2026-12-27: garbage envelope rode IPC
        # and touched the sidecar; judge first, zero touch.
        if not isinstance(request, Mapping):
            raise SidecarUnavailableError(
                "avatar presentation op has no IPC envelope without a Space")
        space_id = judged_avatar_space(request.get("space_id"))
        method = judged_avatar_method(request.get("method"), METHODS)
        params = judged_avatar_params(request.get("params"))
        if space_id is None or method is None or params is None:
            raise SidecarUnavailableError(
                "avatar presentation op has no IPC envelope without a Space")
        try:
            outcome = sidecar.call(
                "avatar.presentation",
                {
                    "space_id": space_id,
                    "op": method,
                    "payload": params,
                },
                space_id=space_id,
            )
        except Exception as exc:  # map typed refusal back to envelope
            message = str(getattr(exc, "message", exc))
            match = re.match(r"^(\w+)(?:\[([^\]]+)\])?: (.*)$", message, re.S)
            if match and match.group(1) == "AvatarPresentationCoreError":
                return {"ok": False, "error": {
                    "name": "AvatarPresentationCoreError",
                    "reason": match.group(2),
                    "message": match.group(3)}}
            raise SidecarUnavailableError(
                "avatar presentation sidecar unavailable: "
                f"{type(exc).__name__}") from exc
        if not isinstance(outcome, Mapping) \
                or "outcome" not in outcome:
            raise SidecarUnavailableError(
                "avatar presentation sidecar unavailable: malformed outcome")
        return {"ok": True, "result": outcome["outcome"]}

    return transport


def _supervisor_transport(request: dict[str, Any]) -> dict[str, Any]:
    from src.dual_engine.computer import ensure_default_supervisor

    return sidecar_transport(ensure_default_supervisor())(request)


_default_client: AvatarPresentationClient | None = None


def default_client() -> AvatarPresentationClient:
    """Default client on the one supervised sidecar (shared with the
    other dual-engine cores; no second supervisor, no one-shot
    default). Node missing / sidecar down raises and the
    validate call fails loudly -- never a fabricated horizon or capacity number."""
    global _default_client
    if _default_client is None:
        from src.dual_engine.computer import default_supervisor

        _default_client = AvatarPresentationClient(
            _supervisor_transport, supervisor=default_supervisor())
    return _default_client


def default_ts_core_path() -> Path:
    override = (
        os.environ.get("JARVIS_DUAL_ENGINE_AVATAR_PRESENTATION_TS_CORE") or ""
    ).strip()
    if override:
        return Path(override)
    return CORE_PATH


def oneshot_client() -> AvatarPresentationClient:
    """Explicit one-shot test transport against the in-repo TS core."""
    return AvatarPresentationClient(node_oneshot_transport(default_ts_core_path()))
