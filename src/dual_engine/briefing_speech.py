"""Python calling contract for the dual-engine briefing speech core.

Single-authority split (Hughes dual-engine ruling, 2026-12-19):
- Briefing read-aloud judgement (markdown link label kept,
  URL removal, line-start list-marker removal, markdown
  mark removal, whitespace collapse/strip, sentence
  punctuation split, max_chars hard-cut/packing, float/
  other max TypeError order; max<1 old infinite loop
  guarded fail-closed) lives ONLY in the TypeScript core
  ``sidecar/src/briefing-speech.ts``, validator judgement
  form after Paperclip (MIT, commit
  76e93e69032b5e95ea6023fbfba7c8f02b5ffb77,
  packages/shared/src/validators/*; packages/shared
  package.json license=MIT, root LICENSE MIT, no
  enterprise/ee/AGPL/BSL/SSPL paths). This module
  deliberately does NOT reimplement any of those rules --
  the former Python judgement in
  ``src/tasks/briefing_speech.py`` was deleted when this
  contract landed; that module is now the adapter over
  this client (the briefing text itself, TTS synthesis
  and broadcast state stay Python single truth; only
  typed facts -- per-codepoint class and the max kind/
  value -- cross IPC, never the text; kept indices map
  back locally).
- If no transport is available the caller must fail
  closed with RuntimeError instead of fabricating
  speech text; no Python fallback decision path runs
  when the core is down.

Space: this module has no Space binding, so calls travel
under the ``global_legacy`` bucket. The signed envelope
and params space must match, and the TS core refuses a
payload ``space_id`` / ``briefing_speech_space_id`` that
disagrees.

Transport is injected like the other cores: the
persistent sidecar host supplies IPC method
``briefing.speech``; the default client is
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

from src.common.brief_value import (
    brief_error_parts,
    judged_brief_method,
    judged_brief_params,
    judged_brief_space,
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

METHODS = frozenset({"clean", "split"})

CORE_PATH = (
    Path(__file__).resolve().parents[2]
    / "sidecar"
    / "src"
    / "briefing-speech.ts"
)


class BriefingSpeechContractError(ComputerContractError):
    """Contract/transport failure. Fail closed on any of these."""


class BriefingSpeechRefusalError(BriefingSpeechContractError):
    """The TS briefing speech core refused; ``reason`` is readable."""

    def __init__(self, reason: str, message: str):
        self.reason = reason
        super().__init__(message or reason)


def envelope_space_id(space_id: Any) -> str:
    """Envelope Space for a call: explicit space, else global bucket.

    brief-check: a container space stringified (secret fields
    included) into the IPC envelope and a huge space rode;
    garbage reads the global bucket, never repr.
    """
    return judged_brief_space(space_id) or GLOBAL_SPACE


def build_request(
    method: str,
    space_id: str,
    params: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Structural contract validation only; semantics are the TS core's.

    brief-check: unhashable method crashed, unknown method
    echoed, bare-string params crashed, secret params rode,
    huge space rode. All judged fail-closed, nothing echoes.
    """
    judged_method = judged_brief_method(method, METHODS)
    if judged_method is None:
        raise BriefingSpeechContractError(
            "unknown briefing speech method")
    judged_space = judged_brief_space(space_id)
    if judged_space is None:
        raise MissingSpaceError("space_id is required")
    judged_params = judged_brief_params(params)
    if judged_params is None:
        raise BriefingSpeechContractError(
            "briefing speech params must be a mapping")
    return {
        "method": judged_method,
        "space_id": judged_space,
        "params": judged_params,
    }


def unwrap_response(response: Mapping[str, Any]) -> Any:
    if not isinstance(response, Mapping):
        raise BriefingSpeechContractError(
            "briefing speech core refused: malformed response")
    if response.get("ok") is True:
        return response.get("result")
    parts = brief_error_parts(response.get("error"))
    if parts["name"] == "BriefingSpeechCoreError" and parts["reason"]:
        raise BriefingSpeechRefusalError(
            parts["reason"], parts["message"])
    raise BriefingSpeechContractError(
        f"{parts['name']}: {parts['message']}")


class BriefingSpeechClient:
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
            raise SidecarUnavailableError(
                "briefing speech sidecar unavailable: "
                f"{type(exc).__name__}") from exc
        return unwrap_response(response)


def sidecar_transport(sidecar: Any) -> Transport:
    """Adapt the single sidecar supervisor/client to the envelope:
    IPC ``briefing.speech`` with op = judgement method.
    A TS refusal is mapped back to the envelope; transport
    failure raises and the caller fails closed — never a local
    decision."""

    def transport(request: dict[str, Any]) -> dict[str, Any]:
        # brief-check: garbage envelope fields rode IPC (secret
        # included), a non-mapping outcome crashed, and sidecar
        # exceptions echoed raw. Garbage raises before the call
        # (zero sidecar touch); exceptions keep only the type
        # name, except a typed TS refusal mapped to envelope.
        if not isinstance(request, Mapping):
            raise SidecarUnavailableError(
                "briefing speech op has no IPC envelope without a Space")
        space_id = judged_brief_space(request.get("space_id"))
        method = judged_brief_method(request.get("method"), METHODS)
        params = judged_brief_params(request.get("params"))
        if space_id is None or method is None or params is None:
            raise SidecarUnavailableError(
                "briefing speech op has no IPC envelope without a Space")
        try:
            outcome = sidecar.call(
                "briefing.speech",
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
            if match and match.group(1) == "BriefingSpeechCoreError":
                return {"ok": False, "error": {
                    "name": "BriefingSpeechCoreError",
                    "reason": match.group(2),
                    "message": match.group(3)}}
            raise SidecarUnavailableError(
                "briefing speech sidecar unavailable: "
                f"{type(exc).__name__}") from exc
        if not isinstance(outcome, Mapping) \
                or "outcome" not in outcome:
            raise SidecarUnavailableError(
                "briefing speech sidecar unavailable: "
                "malformed outcome")
        return {"ok": True, "result": outcome["outcome"]}

    return transport


def _supervisor_transport(request: dict[str, Any]) -> dict[str, Any]:
    from src.dual_engine.computer import ensure_default_supervisor

    return sidecar_transport(ensure_default_supervisor())(request)


_default_client: BriefingSpeechClient | None = None


def default_client() -> BriefingSpeechClient:
    """Default client on the one supervised sidecar (shared with the
    other dual-engine cores; no second supervisor, no one-shot
    default). Node missing / sidecar down raises and the
    call fails loudly -- never a fabricated verdict."""
    global _default_client
    if _default_client is None:
        from src.dual_engine.computer import default_supervisor

        _default_client = BriefingSpeechClient(
            _supervisor_transport, supervisor=default_supervisor())
    return _default_client


def default_ts_core_path() -> Path:
    override = (
        os.environ.get("JARVIS_DUAL_ENGINE_BRIEFING_SPEECH_TS_CORE")
        or ""
    ).strip()
    if override:
        return Path(override)
    return CORE_PATH


def oneshot_client() -> BriefingSpeechClient:
    """Explicit one-shot test transport against the in-repo TS core."""
    return BriefingSpeechClient(
        node_oneshot_transport(default_ts_core_path()))
