"""Python calling contract for the dual-engine voice settings core.

Single-authority split (Hughes dual-engine ruling, 2026-12-19):
- Voice tuning judgement (silence-threshold option
  membership, interrupt duration/cooldown ranges,
  stored-value sanitisation on load and the
  JARVIS_VAD_MIN_SILENCE_MS environment override verdict)
  lives ONLY in the TypeScript core
  ``sidecar/src/voice-settings.ts``, validator judgement form
  after Paperclip (MIT, commit
  76e93e69032b5e95ea6023fbfba7c8f02b5ffb77,
  packages/shared/src/validators/*; packages/shared/package.json
  declares MIT, covered by the repository root LICENSE (MIT),
  no upstream root NOTICE, no enterprise/ee/AGPL/BSL/SSPL
  paths). This module deliberately does NOT reimplement any
  of those rules -- the former Python judgement in
  ``src/voice/settings.py`` was deleted when this contract
  landed; that module is now the adapter over this client
  (file reads/writes, JSON parsing and user-facing error
  texts stay Python single truth; only typed facts -- value
  kind plus numeric value -- and the raw environment string
  cross IPC, never a file path, audio, transcript or
  credential -- error texts are refilled locally from the
  refused field kind).
- If no transport is available the caller must fail closed:
  the call raises and no Python fallback decision path runs
  when the core is down -- no tuning verdict is fabricated.

Space: voice tuning is a global device setting with no
Space of its own, so calls travel under the existing
``global_legacy`` bucket, mirroring the other judgement
cores. The signed envelope and params space must match, and
the TS core refuses a payload ``space_id`` /
``voice_settings_space_id`` that disagrees. The bucket
grants nothing.

Transport is injected like the other cores: the persistent
sidecar host supplies IPC method ``voice.settings``; the
default client is supervisor-backed (the one supervised
sidecar). ``node_oneshot_transport`` remains an explicit
test transport only.
"""
from __future__ import annotations

import os
import re
from collections.abc import Mapping
from pathlib import Path
from typing import Any

from src.common.log_value import judged_jsonable
from src.common.open_value import judged_text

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

METHODS = frozenset({"resolve_load", "validate_save"})

CORE_PATH = (
    Path(__file__).resolve().parents[2]
    / "sidecar"
    / "src"
    / "voice-settings.ts"
)


class VoiceSettingsContractError(ComputerContractError):
    """Contract/transport failure. Fail closed on any of these."""


class VoiceSettingsRefusalError(VoiceSettingsContractError):
    """The TS voice settings core refused; ``reason`` is readable."""

    def __init__(self, reason: str, message: str):
        self.reason = reason
        super().__init__(message or reason)


def envelope_space_id(space_id: Any) -> str:
    """Envelope Space for a call: explicit space, else global bucket."""
    space = judged_text(space_id, 200)
    if not space or any(ch.isspace() for ch in space):
        return GLOBAL_SPACE
    return space


def build_request(
    method: str,
    space_id: str,
    params: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Structural contract validation only; semantics are the TS core's."""
    if not isinstance(method, str) or method not in METHODS:
        raise VoiceSettingsContractError(
            "unknown voice settings method")
    space = judged_text(space_id, 200)
    if not space or any(ch.isspace() for ch in space):
        raise VoiceSettingsContractError("space_id is required")
    if params is not None and not isinstance(params, Mapping):
        raise VoiceSettingsContractError("params malformed")
    return {
        "method": method,
        "space_id": require_space_id(space),
        "params": judged_jsonable(dict(params or {})),
    }


def unwrap_response(response: Mapping[str, Any]) -> Any:
    if not isinstance(response, Mapping):
        raise VoiceSettingsContractError(
            "voice settings core response malformed")
    if response.get("ok") is True:
        return response.get("result")
    error = response.get("error")
    if not isinstance(error, Mapping):
        raise VoiceSettingsContractError(
            "voice settings core refused")
    name = judged_text(error.get("name"), 128)
    message = judged_text(error.get("message"), 500) \
        or "voice settings core refused"
    reason = judged_text(error.get("reason"), 128)
    if name == "VoiceSettingsCoreError" and reason:
        raise VoiceSettingsRefusalError(reason, message)
    raise VoiceSettingsContractError(
        f"{name or 'Error'}: {message}")


class VoiceSettingsClient:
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
                "voice settings sidecar unavailable: "
                f"{type(exc).__name__}") from exc
        return unwrap_response(response)


def sidecar_transport(sidecar: Any) -> Transport:
    """Adapt the single sidecar supervisor/client to the envelope:
    IPC ``voice.settings`` with op = status method.
    A TS refusal is mapped back to the envelope; transport
    failure raises and the caller fails closed — never a local
    decision."""

    def transport(request: dict[str, Any]) -> dict[str, Any]:
        if not isinstance(request, Mapping):
            raise SidecarUnavailableError(
                "voice settings op request malformed")
        space_id = judged_text(request.get("space_id"), 200)
        if not space_id:
            raise SidecarUnavailableError(
                "voice settings op has no IPC envelope without a Space"
            )
        try:
            outcome = sidecar.call(
                "voice.settings",
                {
                    "space_id": space_id,
                    "op": judged_text(request.get("method"), 64),
                    "payload": judged_jsonable(
                        dict(request.get("params") or {})
                        if isinstance(request.get("params"), Mapping)
                        else {}),
                },
                space_id=space_id,
            )
        except Exception as exc:  # map typed refusal back to envelope
            message = judged_text(
                getattr(exc, "message", None), 500) \
                or type(exc).__name__
            match = re.match(r"^(\w+)(?:\[([^\]]+)\])?: (.*)$", message, re.S)
            if match and match.group(1) == "VoiceSettingsCoreError":
                return {"ok": False, "error": {
                    "name": "VoiceSettingsCoreError",
                    "reason": match.group(2),
                    "message": match.group(3)}}
            raise SidecarUnavailableError(
                "voice settings sidecar unavailable: "
                f"{type(exc).__name__}") from exc
        if not isinstance(outcome, Mapping) \
                or "outcome" not in outcome:
            raise SidecarUnavailableError(
                "voice settings sidecar outcome malformed")
        return {"ok": True, "result": outcome["outcome"]}

    return transport


def _supervisor_transport(request: dict[str, Any]) -> dict[str, Any]:
    from src.dual_engine.computer import ensure_default_supervisor

    return sidecar_transport(ensure_default_supervisor())(request)


_default_client: VoiceSettingsClient | None = None


def default_client() -> VoiceSettingsClient:
    """Default client on the one supervised sidecar (shared with the
    other dual-engine cores; no second supervisor, no one-shot
    default). Node missing / sidecar down raises and the
    status call fails loudly -- never a fabricated tuning verdict."""
    global _default_client
    if _default_client is None:
        from src.dual_engine.computer import default_supervisor

        _default_client = VoiceSettingsClient(
            _supervisor_transport, supervisor=default_supervisor())
    return _default_client


def default_ts_core_path() -> Path:
    override = (
        os.environ.get("JARVIS_DUAL_ENGINE_VOICE_SETTINGS_TS_CORE") or ""
    ).strip()
    if override:
        return Path(override)
    return CORE_PATH


def oneshot_client() -> VoiceSettingsClient:
    """Explicit one-shot test transport against the in-repo TS core."""
    return VoiceSettingsClient(node_oneshot_transport(default_ts_core_path()))
