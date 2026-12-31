"""Python calling contract for the dual-engine utf16 slice core.

Single-authority split (Hughes dual-engine ruling, 2026-12-19):
- UTF-16-safe slicing/truncation judgement (trailing
  high-surrogate avoidance, negative indices counted in
  UTF-16 code units, surrogate pairs never split,
  math.floor limit, exceeds-limit check, marker reserve
  and Python rstrip trim, old weird-type error order)
  lives ONLY in the TypeScript core
  ``sidecar/src/utf16-slice.ts``, after OpenClaw (MIT,
  commit 66c4daa as registered,
  packages/normalization-core/src/utf16-slice.ts; root
  LICENSE MIT, no enterprise/ee/AGPL/BSL/SSPL paths).
  This module deliberately does NOT reimplement any of
  those rules -- the former Python judgement in
  ``src/integrations/openclaw/utf16_slice.py`` was
  deleted when this contract landed; that module is now
  the adapter over this client (the text itself and
  UTF-16 encode/decode stay Python single truth; only
  typed facts -- per-unit surrogate class,
  per-codepoint unit count and Python-whitespace class,
  index/limit kind and value -- cross IPC, never the
  text; unit ranges map back locally).
- If no transport is available the caller must fail
  closed with RuntimeError instead of fabricating a
  slicing result; no Python fallback decision path runs
  when the core is down. (The channel caller keeps its
  documented fail-open-to-original behaviour.)

Space: this module has no Space binding, so calls travel
under the ``global_legacy`` bucket. The signed envelope
and params space must match, and the TS core refuses a
payload ``space_id`` / ``utf16_slice_space_id`` that
disagrees.

Transport is injected like the other cores: the
persistent sidecar host supplies IPC method
``utf16.slice``; the default client is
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

from src.common.encoding_value import (
    encoding_envelope_space,
    encoding_error_parts,
    encoding_method_or_none,
    encoding_params_or_none,
    encoding_space_or_none,
    encoding_utf16_verdict_or_none,
)

from .computer import (
    ComputerContractError,
    SidecarUnavailableError,
    Transport,
    node_oneshot_transport,
)

#: Envelope bucket for explicitly unbound calls; mirrors
#: src.ai.runtime_scope.GLOBAL_SPACE without importing the AI layer.
GLOBAL_SPACE = "global_legacy"

METHODS = frozenset({"judge"})

CORE_PATH = (
    Path(__file__).resolve().parents[2]
    / "sidecar"
    / "src"
    / "utf16-slice.ts"
)


class Utf16SliceContractError(ComputerContractError):
    """Contract/transport failure. Fail closed on any of these."""


class Utf16SliceRefusalError(Utf16SliceContractError):
    """The TS utf16 slice core refused; ``reason`` is readable."""

    def __init__(self, reason: str, message: str):
        self.reason = reason
        super().__init__(message or reason)


def envelope_space_id(space_id: Any = None) -> str:
    """Envelope Space: bounded single token, else global bucket."""
    return encoding_envelope_space(space_id)


def build_request(
    method: str,
    space_id: str,
    params: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Structural contract validation only; semantics are the TS core's."""
    judged_method = encoding_method_or_none(method, METHODS)
    if judged_method is None:
        raise Utf16SliceContractError("unknown utf16 slice method")
    judged_space = GLOBAL_SPACE if space_id is None \
        else encoding_space_or_none(space_id)
    if judged_space is None:
        raise Utf16SliceContractError("utf16 slice space is invalid")
    judged_params = encoding_params_or_none(params, "utf16")
    if judged_params is None:
        raise Utf16SliceContractError("utf16 slice params are invalid")
    return {
        "method": judged_method,
        "space_id": judged_space,
        "params": judged_params,
    }


def unwrap_response(response: Mapping[str, Any]) -> Any:
    if type(response) is dict and dict.get(response, "ok") is True:
        return dict.get(response, "result")
    error = dict.get(response, "error") \
        if type(response) is dict else None
    parts = encoding_error_parts(error, "utf16")
    if parts["name"] == "Utf16SliceCoreError" and parts["reason"]:
        raise Utf16SliceRefusalError(parts["reason"], parts["message"])
    raise Utf16SliceContractError(parts["message"])


class Utf16SliceClient:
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
        except Exception as exc:  # transport boundary: fail closed
            raise SidecarUnavailableError(
                "utf16 slice sidecar unavailable: "
                f"{type(exc).__name__}") from None
        verdict = unwrap_response(response)
        judged = encoding_utf16_verdict_or_none(
            request["params"], verdict)
        if judged is None:
            raise Utf16SliceContractError(
                "utf16 slice verdict is invalid")
        return judged


def sidecar_transport(sidecar: Any) -> Transport:
    """Adapt the single sidecar supervisor/client to the envelope:
    IPC ``utf16.slice`` with op = judgement method.
    A TS refusal is mapped back to the envelope; transport
    failure raises and the caller fails closed — never a local
    decision."""

    def transport(request: dict[str, Any]) -> dict[str, Any]:
        judged = build_request(
            request.get("method") if type(request) is dict else None,
            request.get("space_id") if type(request) is dict else None,
            request.get("params") if type(request) is dict else None)
        space_id = judged["space_id"]
        try:
            outcome = sidecar.call(
                "utf16.slice",
                {
                    "space_id": space_id,
                    "op": judged["method"],
                    "payload": judged["params"],
                },
                space_id=space_id,
            )
        except Exception as exc:  # map typed refusal back to envelope
            raw = getattr(exc, "message", exc)
            message = raw if type(raw) is str else ""
            match = re.match(r"^(\w+)(?:\[([^\]]+)\])?: (.*)$", message, re.S)
            if match and match.group(1) == "Utf16SliceCoreError":
                return {"ok": False, "error": {
                    "name": "Utf16SliceCoreError",
                    "reason": match.group(2),
                    "message": match.group(3)}}
            raise SidecarUnavailableError(
                "utf16 slice sidecar unavailable: "
                f"{type(exc).__name__}") from None
        result = dict.get(outcome, "outcome") \
            if type(outcome) is dict else None
        if result is None:
            raise SidecarUnavailableError(
                "utf16 slice sidecar unavailable: bad outcome")
        return {"ok": True, "result": result}

    return transport


def _supervisor_transport(request: dict[str, Any]) -> dict[str, Any]:
    from src.dual_engine.computer import ensure_default_supervisor

    return sidecar_transport(ensure_default_supervisor())(request)


_default_client: Utf16SliceClient | None = None


def default_client() -> Utf16SliceClient:
    """Default client on the one supervised sidecar (shared with the
    other dual-engine cores; no second supervisor, no one-shot
    default). Node missing / sidecar down raises and the
    call fails loudly -- never a fabricated verdict."""
    global _default_client
    if _default_client is None:
        from src.dual_engine.computer import default_supervisor

        _default_client = Utf16SliceClient(
            _supervisor_transport, supervisor=default_supervisor())
    return _default_client


def default_ts_core_path() -> Path:
    override = (
        os.environ.get("JARVIS_DUAL_ENGINE_UTF16_SLICE_TS_CORE")
        or ""
    ).strip()
    if override:
        return Path(override)
    return CORE_PATH


def oneshot_client() -> Utf16SliceClient:
    """Explicit one-shot test transport against the in-repo TS core."""
    return Utf16SliceClient(
        node_oneshot_transport(default_ts_core_path()))
