"""Python calling contract for the dual-engine notify shorten core.

Single-authority split (Hughes dual-engine ruling, 2026-12-19):
- Notification text shortening judgement (Python-whitespace
  split collapse to single spaces, whole-value return at or
  under the limit, limit-1 truncation with trailing-space
  strip and ellipsis, zero/negative limit slice quirks,
  float/other limit TypeError order) lives ONLY in the
  TypeScript core ``sidecar/src/notify-shorten.ts``,
  validator judgement form after Paperclip (MIT, commit
  76e93e69032b5e95ea6023fbfba7c8f02b5ffb77,
  packages/shared/src/validators/*; packages/shared
  package.json license=MIT, root LICENSE MIT, no
  enterprise/ee/AGPL/BSL/SSPL paths). This module
  deliberately does NOT reimplement any of those rules --
  the former Python judgement in ``src/tasks/notify_text.py``
  was deleted when this contract landed; that module is
  now the adapter over this client (the notification text
  itself and push delivery stay Python single truth; only
  typed facts -- per-codepoint whitespace class and the
  limit kind/value -- cross IPC, never the text; kept
  indices map back locally).
- If no transport is available the caller must fail
  closed with RuntimeError instead of fabricating
  notification text; no Python fallback decision path
  runs when the core is down.

Space: this module has no Space binding, so calls travel
under the ``global_legacy`` bucket. The signed envelope
and params space must match, and the TS core refuses a
payload ``space_id`` / ``notify_shorten_space_id`` that
disagrees.

Transport is injected like the other cores: the
persistent sidecar host supplies IPC method
``notify.shorten``; the default client is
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

METHODS = frozenset({"shorten"})

CORE_PATH = (
    Path(__file__).resolve().parents[2]
    / "sidecar"
    / "src"
    / "notify-shorten.ts"
)


class NotifyShortenContractError(ComputerContractError):
    """Contract/transport failure. Fail closed on any of these."""


class NotifyShortenRefusalError(NotifyShortenContractError):
    """The TS notify shorten core refused; ``reason`` is readable."""

    def __init__(self, reason: str, message: str):
        self.reason = reason
        super().__init__(message or reason)


def envelope_space_id(space_id: Any) -> str:
    """Envelope Space: judged single token, else global bucket.

    Container/huge space never str()-ifies (secret repr) into IPC.
    """
    from src.common.notify_value import judged_notify_space

    return judged_notify_space(space_id) or GLOBAL_SPACE


def build_request(
    method: str,
    space_id: str,
    params: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Structural contract validation only; semantics are the TS core's."""
    from src.common.notify_value import (
        judged_notify_method, judged_notify_params,
        judged_notify_space)

    judged_method = judged_notify_method(method, METHODS)
    if judged_method is None:
        raise NotifyShortenContractError(
            "unknown notify shorten method")
    judged_params = judged_notify_params(params)
    if judged_params is None:
        raise NotifyShortenContractError(
            "notify shorten params must be a mapping")
    return {
        "method": judged_method,
        "space_id": require_space_id(judged_notify_space(space_id)),
        "params": judged_params,
    }


def unwrap_response(response: Any) -> Any:
    if isinstance(response, Mapping) and response.get("ok") is True:
        return response.get("result")
    from src.common.notify_value import notify_error_parts

    error = response.get("error") if isinstance(response, Mapping) else None
    parts = notify_error_parts(error)
    if parts["name"] == "NotifyShortenCoreError" and parts["reason"]:
        raise NotifyShortenRefusalError(parts["reason"],
                                        parts["message"])
    raise NotifyShortenContractError(
        f"{parts['name']}: {parts['message']}")


class NotifyShortenClient:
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
                "notify shorten sidecar unavailable: "
                f"{type(exc).__name__}") from exc
        return unwrap_response(response)


def sidecar_transport(sidecar: Any) -> Transport:
    """Adapt the single sidecar supervisor/client to the envelope:
    IPC ``notify.shorten`` with op = judgement method.
    A TS refusal is mapped back to the envelope; transport
    failure raises and the caller fails closed — never a local
    decision."""

    def transport(request: dict[str, Any]) -> dict[str, Any]:
        from src.common.notify_value import (
            judged_notify_method, judged_notify_params,
            judged_notify_space)

        space_id = judged_notify_space(request.get("space_id")) or ""
        method = judged_notify_method(request.get("method"), METHODS)
        params = judged_notify_params(request.get("params"))
        if method is None or params is None:
            raise SidecarUnavailableError(
                "notify shorten op has no judged method/params")
        if not space_id:
            raise SidecarUnavailableError(
                "notify shorten op has no IPC envelope without a Space"
            )
        try:
            outcome = sidecar.call(
                "notify.shorten",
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
            if match and match.group(1) == "NotifyShortenCoreError":
                return {"ok": False, "error": {
                    "name": "NotifyShortenCoreError",
                    "reason": match.group(2),
                    "message": match.group(3)}}
            raise SidecarUnavailableError(
                "notify shorten sidecar unavailable: "
                f"{type(exc).__name__}") from exc
        if not isinstance(outcome, Mapping) or "outcome" not in outcome:
            raise SidecarUnavailableError(
                "notify shorten sidecar unavailable: bad outcome")
        return {"ok": True, "result": outcome["outcome"]}

    return transport


def _supervisor_transport(request: dict[str, Any]) -> dict[str, Any]:
    from src.dual_engine.computer import ensure_default_supervisor

    return sidecar_transport(ensure_default_supervisor())(request)


_default_client: NotifyShortenClient | None = None


def default_client() -> NotifyShortenClient:
    """Default client on the one supervised sidecar (shared with the
    other dual-engine cores; no second supervisor, no one-shot
    default). Node missing / sidecar down raises and the
    call fails loudly -- never a fabricated verdict."""
    global _default_client
    if _default_client is None:
        from src.dual_engine.computer import default_supervisor

        _default_client = NotifyShortenClient(
            _supervisor_transport, supervisor=default_supervisor())
    return _default_client


def default_ts_core_path() -> Path:
    override = (
        os.environ.get("JARVIS_DUAL_ENGINE_NOTIFY_SHORTEN_TS_CORE")
        or ""
    ).strip()
    if override:
        return Path(override)
    return CORE_PATH


def oneshot_client() -> NotifyShortenClient:
    """Explicit one-shot test transport against the in-repo TS core."""
    return NotifyShortenClient(
        node_oneshot_transport(default_ts_core_path()))
