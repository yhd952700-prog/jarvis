"""Python calling contract for the dual-engine daily summary core.

Single-authority split (Hughes dual-engine ruling, 2026-12-19):
- Daily summary judgement (target-day outputs and token
  total with the int(total or (in+out)) conversion quirks,
  worked-bot selection, done/blocked audit-event
  classification with caller blocked labels merged into
  the sorted unique set, and human event-name selection
  through the owner label table capped at ten) lives ONLY
  in the TypeScript core ``sidecar/src/daily-summary.ts``,
  validator judgement form after Paperclip (MIT, commit
  76e93e69032b5e95ea6023fbfba7c8f02b5ffb77,
  packages/shared/src/validators/*; packages/shared/package.json
  declares MIT, covered by the repository root LICENSE (MIT),
  no upstream root NOTICE, no enterprise/ee/AGPL/BSL/SSPL
  paths). This module deliberately does NOT reimplement any
  of those rules -- the former Python judgement in
  ``src/tasks/daily_summary.py`` was deleted when this
  contract landed; that module is now the adapter over this
  client (data sources, archive/scheduler, owner-text
  rendering and bot names stay Python single truth; only
  typed facts -- is-target-day booleans, numeric value
  facts, identity-encoded bot codes with sort ranks, and
  system outcome/event-type strings -- cross IPC, never a
  bot name, item id/title, audit principal or credential).
- If no transport is available the caller must fail closed:
  the call raises and no Python fallback decision path runs
  when the core is down -- no summary verdict is fabricated.

Space: the summary is for the local owner with no Space of
its own, so calls travel under the existing
``global_legacy`` bucket, mirroring the other judgement
cores. The signed envelope and params space must match, and
the TS core refuses a payload ``space_id`` /
``daily_summary_space_id`` that disagrees. The bucket
grants nothing.

Transport is injected like the other cores: the persistent
sidecar host supplies IPC method ``ops.daily_summary``; the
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

from src.common.summary_value import (
    judged_summary_method,
    judged_summary_params,
    judged_summary_space,
    summary_error_parts,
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

METHODS = frozenset({"build"})

CORE_PATH = (
    Path(__file__).resolve().parents[2]
    / "sidecar"
    / "src"
    / "daily-summary.ts"
)


class DailySummaryContractError(ComputerContractError):
    """Contract/transport failure. Fail closed on any of these."""


class DailySummaryRefusalError(DailySummaryContractError):
    """The TS daily summary core refused; ``reason`` is readable."""

    def __init__(self, reason: str, message: str):
        self.reason = reason
        super().__init__(message or reason)


def envelope_space_id(space_id: Any) -> str:
    """Envelope Space for a call: explicit space, else global bucket.

    summary-check-b: a container space stringified (secret fields
    included) into the IPC envelope and a huge space rode; garbage
    reads the global bucket, never repr.
    """
    return judged_summary_space(space_id) or GLOBAL_SPACE


def build_request(
    method: str,
    space_id: str,
    params: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Structural contract validation only; semantics are the TS core's.

    summary-check-b: unhashable method crashed, unknown method
    echoed, bare-string params crashed, secret params rode, huge
    space rode. All judged fail-closed, nothing echoes.
    """
    judged_method = judged_summary_method(method, METHODS)
    if judged_method is None:
        raise DailySummaryContractError(
            "unknown daily summary method")
    judged_space = judged_summary_space(space_id)
    if judged_space is None:
        raise MissingSpaceError("space_id is required")
    judged_params = judged_summary_params(params)
    if judged_params is None:
        raise DailySummaryContractError(
            "daily summary params must be a mapping")
    return {
        "method": judged_method,
        "space_id": judged_space,
        "params": judged_params,
    }


def unwrap_response(response: Mapping[str, Any]) -> Any:
    if not isinstance(response, Mapping):
        raise DailySummaryContractError(
            "daily summary core refused: malformed response")
    if response.get("ok") is True:
        return response.get("result")
    parts = summary_error_parts(response.get("error"), "daily summary")
    if parts["name"] == "DailySummaryCoreError" and parts["reason"]:
        raise DailySummaryRefusalError(parts["reason"], parts["message"])
    raise DailySummaryContractError(
        f"{parts['name']}: {parts['message']}")


class DailySummaryClient:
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
                "daily summary sidecar unavailable: "
                f"{type(exc).__name__}") from exc
        return unwrap_response(response)


def sidecar_transport(sidecar: Any) -> Transport:
    """Adapt the single sidecar supervisor/client to the envelope:
    IPC ``ops.daily_summary`` with op = build method.
    A TS refusal is mapped back to the envelope; transport
    failure raises and the caller fails closed — never a local
    decision."""

    def transport(request: dict[str, Any]) -> dict[str, Any]:
        # summary-check-b: garbage envelope fields rode IPC (secret
        # included), a non-mapping outcome crashed, and sidecar
        # exceptions echoed raw. Garbage raises before the call
        # (zero sidecar touch); exceptions keep only the type name,
        # except a typed TS refusal mapped back to the envelope.
        if not isinstance(request, Mapping):
            raise SidecarUnavailableError(
                "daily summary op has no IPC envelope without a Space"
            )
        space_id = judged_summary_space(request.get("space_id"))
        method = judged_summary_method(request.get("method"), METHODS)
        params = judged_summary_params(request.get("params"))
        if space_id is None or method is None or params is None:
            raise SidecarUnavailableError(
                "daily summary op has no IPC envelope without a Space"
            )
        try:
            outcome = sidecar.call(
                "ops.daily_summary",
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
            if match and match.group(1) == "DailySummaryCoreError":
                return {"ok": False, "error": {
                    "name": "DailySummaryCoreError",
                    "reason": match.group(2),
                    "message": match.group(3)}}
            raise SidecarUnavailableError(
                "daily summary sidecar unavailable: "
                f"{type(exc).__name__}") from exc
        if not isinstance(outcome, Mapping) or "outcome" not in outcome:
            raise SidecarUnavailableError(
                "daily summary sidecar unavailable: malformed outcome")
        return {"ok": True, "result": outcome["outcome"]}

    return transport


def _supervisor_transport(request: dict[str, Any]) -> dict[str, Any]:
    from src.dual_engine.computer import ensure_default_supervisor

    return sidecar_transport(ensure_default_supervisor())(request)


_default_client: DailySummaryClient | None = None


def default_client() -> DailySummaryClient:
    """Default client on the one supervised sidecar (shared with the
    other dual-engine cores; no second supervisor, no one-shot
    default). Node missing / sidecar down raises and the
    call fails loudly -- never a fabricated summary verdict."""
    global _default_client
    if _default_client is None:
        from src.dual_engine.computer import default_supervisor

        _default_client = DailySummaryClient(
            _supervisor_transport, supervisor=default_supervisor())
    return _default_client


def default_ts_core_path() -> Path:
    override = (
        os.environ.get("JARVIS_DUAL_ENGINE_DAILY_SUMMARY_TS_CORE") or ""
    ).strip()
    if override:
        return Path(override)
    return CORE_PATH


def oneshot_client() -> DailySummaryClient:
    """Explicit one-shot test transport against the in-repo TS core."""
    return DailySummaryClient(node_oneshot_transport(default_ts_core_path()))
