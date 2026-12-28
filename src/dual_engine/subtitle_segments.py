"""Python calling contract for the dual-engine subtitle segments core.

Single-authority split (Hughes dual-engine ruling, 2026-12-19):
- Subtitle segment cleaning judgement (empty-text skip
  before time validation, field conversion error order,
  0 <= start < end validity, stable (start, end) sort,
  speaker label number, millisecond round-half-even with
  NaN/infinity failure shapes) lives ONLY in the
  TypeScript core ``sidecar/src/subtitle-segments.ts``,
  validator judgement form after Paperclip (MIT, commit
  76e93e69032b5e95ea6023fbfba7c8f02b5ffb77,
  packages/shared/src/validators/*; packages/shared
  package.json license=MIT, root LICENSE MIT, no
  enterprise/ee/AGPL/BSL/SSPL paths). This module
  deliberately does NOT reimplement any of those rules --
  the former Python judgement in ``src/voice/subtitles.py``
  was deleted when this contract landed; that module is
  now the adapter over this client (segment extraction,
  the subtitle text itself, pysubs2 serialization and
  message texts stay Python single truth; only typed
  facts -- text presence, time values with nan/inf kinds,
  conversion-error markers, speaker integer -- cross IPC,
  never subtitle text; codes map back locally).
- If no transport is available the caller must fail
  closed with RuntimeError instead of fabricating
  subtitle output; no Python fallback decision path
  runs when the core is down.

Space: this module has no Space binding, so calls travel
under the ``global_legacy`` bucket. The signed envelope
and params space must match, and the TS core refuses a
payload ``space_id`` / ``subtitle_segments_space_id``
that disagrees.

Transport is injected like the other cores: the
persistent sidecar host supplies IPC method
``voice.subtitle_segments``; the default client is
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

from src.common.subtitle_value import plain_text_or_empty, space_or_global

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

METHODS = frozenset({"clean"})

CORE_PATH = (
    Path(__file__).resolve().parents[2]
    / "sidecar"
    / "src"
    / "subtitle-segments.ts"
)


class SubtitleSegmentsContractError(ComputerContractError):
    """Contract/transport failure. Fail closed on any of these."""


class SubtitleSegmentsRefusalError(SubtitleSegmentsContractError):
    """The TS subtitle segments core refused; ``reason`` is readable."""

    def __init__(self, reason: str, message: str):
        self.reason = reason
        super().__init__(message or reason)


def envelope_space_id(space_id: Any) -> str:
    """Envelope Space for a call: explicit space, else global bucket."""
    return space_or_global(space_id, GLOBAL_SPACE)


def build_request(
    method: str,
    space_id: str,
    params: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Structural contract validation only; semantics are the TS core's."""
    if type(method) is not str or method not in METHODS:
        raise SubtitleSegmentsContractError(
            "unknown subtitle segments method")
    # Exact dict (subtitle-check-b): evil Mapping get/keys
    # fabricated params crossing IPC.
    if params is not None and type(params) is not dict:
        raise SubtitleSegmentsContractError(
            "subtitle segments params must be a mapping")
    clean_params = dict(params or {})
    if len(clean_params) > 64 or any(
            type(key) is not str or len(key) > 128
            for key in clean_params):
        raise SubtitleSegmentsContractError(
            "subtitle segments params must be a mapping")
    return {
        "method": method,
        "space_id": require_space_id(space_id),
        "params": clean_params,
    }


def unwrap_response(response: Mapping[str, Any]) -> Any:
    # Exact dicts (subtitle-check-b): evil Mapping fabricated
    # ok/result; refusal name/message/reason rode secret/bidi
    # and unbounded reason out.
    if type(response) is not dict:
        raise SubtitleSegmentsContractError(
            "subtitle segments core unavailable: bad response")
    if response.get("ok") is True:
        return response.get("result")
    error = response.get("error")
    if type(error) is not dict:
        raise SubtitleSegmentsContractError(
            "subtitle segments core unavailable: bad response")
    raw_name = error.get("name")
    name = plain_text_or_empty(raw_name) \
        if type(raw_name) is str and len(raw_name) <= 128 else ""
    name = name or "Error"
    raw_message = error.get("message")
    message = plain_text_or_empty(raw_message) \
        if type(raw_message) is str and len(raw_message) <= 2000 \
        else ""
    message = message or "subtitle segments core refused"
    raw_reason = error.get("reason")
    reason = plain_text_or_empty(raw_reason) \
        if type(raw_reason) is str and len(raw_reason) <= 128 \
        else ""
    if name == "SubtitleSegmentsCoreError" and reason:
        raise SubtitleSegmentsRefusalError(reason, message)
    raise SubtitleSegmentsContractError(f"{name}: {message}")


class SubtitleSegmentsClient:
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
                "subtitle segments sidecar unavailable: "
                + (plain_text_or_empty(str(exc)[:2000])
                   or "transport failed")) from exc
        return unwrap_response(response)


def sidecar_transport(sidecar: Any) -> Transport:
    """Adapt the single sidecar supervisor/client to the envelope:
    IPC ``voice.subtitle_segments`` with op = judgement method.
    A TS refusal is mapped back to the envelope; transport
    failure raises and the caller fails closed — never a local
    decision."""

    def transport(request: dict[str, Any]) -> dict[str, Any]:
        if type(request) is not dict:
            raise SidecarUnavailableError(
                "subtitle segments sidecar unavailable: bad request")
        raw_space = request.get("space_id")
        space_id = raw_space if type(raw_space) is str else ""
        if not space_id:
            raise SidecarUnavailableError(
                "subtitle segments op has no IPC envelope without a Space"
            )
        try:
            outcome = sidecar.call(
                "voice.subtitle_segments",
                {
                    "space_id": space_id,
                    "op": request["method"],
                    "payload": dict(request.get("params"))
                    if type(request.get("params")) is dict
                    else {},
                },
                space_id=space_id,
            )
        except Exception as exc:  # map typed refusal back to envelope
            message = str(getattr(exc, "message", exc))
            match = re.match(r"^(\w+)(?:\[([^\]]+)\])?: (.*)$", message, re.S)
            if match and match.group(1) == "SubtitleSegmentsCoreError":
                return {"ok": False, "error": {
                    "name": "SubtitleSegmentsCoreError",
                    "reason": match.group(2),
                    "message": match.group(3)}}
            raise SidecarUnavailableError(
                "subtitle segments sidecar unavailable: "
                + (plain_text_or_empty(message[:2000])
                   or "transport failed")) from exc
        if type(outcome) is not dict or "outcome" not in outcome:
            raise SidecarUnavailableError(
                "subtitle segments sidecar unavailable: bad outcome")
        return {"ok": True, "result": outcome["outcome"]}

    return transport


def _supervisor_transport(request: dict[str, Any]) -> dict[str, Any]:
    from src.dual_engine.computer import ensure_default_supervisor

    return sidecar_transport(ensure_default_supervisor())(request)


_default_client: SubtitleSegmentsClient | None = None


def default_client() -> SubtitleSegmentsClient:
    """Default client on the one supervised sidecar (shared with the
    other dual-engine cores; no second supervisor, no one-shot
    default). Node missing / sidecar down raises and the
    call fails loudly -- never a fabricated verdict."""
    global _default_client
    if _default_client is None:
        from src.dual_engine.computer import default_supervisor

        _default_client = SubtitleSegmentsClient(
            _supervisor_transport, supervisor=default_supervisor())
    return _default_client


def default_ts_core_path() -> Path:
    override = (
        os.environ.get("JARVIS_DUAL_ENGINE_SUBTITLE_SEGMENTS_TS_CORE")
        or ""
    ).strip()
    if override:
        return Path(override)
    return CORE_PATH


def oneshot_client() -> SubtitleSegmentsClient:
    """Explicit one-shot test transport against the in-repo TS core."""
    return SubtitleSegmentsClient(
        node_oneshot_transport(default_ts_core_path()))
