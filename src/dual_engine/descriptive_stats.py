"""Python calling contract for the dual-engine descriptive stats core.

Single-authority split (Hughes dual-engine ruling, 2026-12-19):
- Descriptive stats judgement (sample/threshold validation with
  exact Chinese refusal texts, summary count/mean/median/
  sample-std/min/max/sum, the (mean, sample-std) pair, z-score
  outlier indices, empty/single-sample zero contract, scaled
  computation with result-overflow refusal) lives ONLY in the
  TypeScript core ``sidecar/src/descriptive-stats.ts``,
  validator judgement form after Paperclip (MIT, commit
  76e93e69032b5e95ea6023fbfba7c8f02b5ffb77,
  packages/shared/src/validators/*; packages/shared/package.json
  declares MIT, covered by the repository root LICENSE (MIT), no
  upstream root NOTICE, no enterprise/ee/AGPL/BSL/SSPL paths).
  This module deliberately does NOT reimplement any of those
  rules -- the former Python judgement in
  ``src/common/descriptive_stats.py`` (numpy mean/median/std)
  was deleted when this contract landed; that module is now the
  adapter over this client (the sample sources -- ada analysis,
  opportunity radar, human-eval aggregation -- stay Python
  single truth; only numeric samples and the threshold cross
  the IPC boundary, never user content or a credential).
- If no transport is available the caller must fail closed: the
  adapter raises and the statistics call fails loudly -- no
  summary is fabricated and no Python fallback decision path
  runs when the core is down.

Space: statistics callers are global reports with no Space of
their own, so calls travel under the existing ``global_legacy``
bucket, mirroring license assessment, version change, vendor
preset and series forecast. The signed envelope and params
space must match, and the TS core refuses a payload
``space_id`` / ``stats_space_id`` that disagrees. The bucket
grants nothing.

Transport is injected like the other cores: the persistent
sidecar host supplies IPC method ``stats.descriptive``; the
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

from src.common.series_value import (
    judged_series_envelope_or_none,
    judged_series_method,
    judged_series_params,
    judged_series_space,
    series_error_parts,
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

METHODS = frozenset({"summary", "mean_std", "outliers"})

CORE_PATH = (
    Path(__file__).resolve().parents[2]
    / "sidecar"
    / "src"
    / "descriptive-stats.ts"
)


class DescriptiveStatsContractError(ComputerContractError):
    """Contract/transport failure. Fail closed on any of these."""


def _exc_name(exc: BaseException) -> str:
    name = type(exc).__name__
    if type(name) is str and 0 < len(name) <= 64 and all(
            c.isalnum() or c in "._" for c in name):
        from src.common.redaction import contains_secret
        if not contains_secret(name):
            return name
    return "Exception"


class DescriptiveStatsRefusalError(DescriptiveStatsContractError):
    """The TS descriptive stats core refused; ``reason`` is readable."""

    def __init__(self, reason: str, message: str):
        self.reason = reason
        super().__init__(message or reason)


def envelope_space_id(space_id: Any) -> str:
    """Envelope Space: explicit space, else global bucket.
    series-check 2026-12-27: container space stringified
    (secret included); garbage reads global."""
    return judged_series_space(space_id) or GLOBAL_SPACE


def build_request(
    method: str,
    space_id: str,
    params: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Structural contract validation only; semantics are the
    TS core's. series-check: unhashable method crashed,
    unknown echoed, secret params rode. All judged."""
    judged_method = judged_series_method(method, METHODS)
    if judged_method is None:
        raise DescriptiveStatsContractError(
            "unknown descriptive stats method")
    judged_space = judged_series_space(space_id)
    if judged_space is None:
        raise MissingSpaceError("space_id is required")
    judged_params = judged_series_params(params)
    if judged_params is None:
        raise DescriptiveStatsContractError(
            "descriptive stats params must be a mapping")
    return {"method": judged_method, "space_id": judged_space,
            "params": judged_params}


def unwrap_response(response: Mapping[str, Any]) -> Any:
    # series-check-b: evil mapping hooks forged ok/result.
    envelope = judged_series_envelope_or_none(response)
    if envelope is None:
        raise DescriptiveStatsContractError(
            "descriptive stats core refused: malformed response")
    if envelope["ok"] is True:
        return envelope["result"]
    parts = series_error_parts(envelope.get("error"))
    if parts["name"] == "DescriptiveStatsCoreError" \
            and parts["reason"]:
        raise DescriptiveStatsRefusalError(
            parts["reason"], parts["message"])
    raise DescriptiveStatsContractError(
        f"{parts['name']}: {parts['message']}")


class DescriptiveStatsClient:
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
                "descriptive stats sidecar unavailable: "
                f"{_exc_name(exc)}") from exc
        return unwrap_response(response)


def sidecar_transport(sidecar: Any) -> Transport:
    """Adapt the single sidecar supervisor/client to the envelope:
    IPC ``stats.descriptive`` with op = stats method.
    A TS refusal is mapped back to the envelope; transport
    failure raises and the caller fails closed — never a local
    decision."""

    def transport(request: dict[str, Any]) -> dict[str, Any]:
        # series-check: garbage envelope rode IPC and touched
        # the sidecar; judge first.
        if type(request) is not dict:
            raise SidecarUnavailableError(
                "descriptive stats op has no IPC envelope "
                "without a Space")
        space_id = judged_series_space(dict.get(request, "space_id"))
        method = judged_series_method(
            dict.get(request, "method"), METHODS)
        params = judged_series_params(dict.get(request, "params"))
        if space_id is None or method is None or params is None:
            raise SidecarUnavailableError(
                "descriptive stats op has no IPC envelope "
                "without a Space")
        try:
            outcome = sidecar.call(
                "stats.descriptive",
                {"space_id": space_id, "op": method,
                 "payload": params},
                space_id=space_id,
            )
        except Exception as exc:  # map typed refusal back
            store = getattr(exc, "__dict__", None)
            raw = None
            if type(store) is dict:
                raw = store.get("message") or store.get("reason")
            if type(raw) is not str and type(exc.args) is tuple \
                    and len(exc.args) == 1:
                raw = exc.args[0]
            message = raw if type(raw) is str else ""
            match = re.match(
                r"^(\w+)(?:\[([^\]]+)\])?: (.*)$", message, re.S)
            if match and match.group(1) == \
                    "DescriptiveStatsCoreError":
                parts = series_error_parts({
                    "name": "DescriptiveStatsCoreError",
                    "reason": match.group(2),
                    "message": match.group(3)})
                return {"ok": False, "error": {
                    "name": parts["name"],
                    "reason": parts["reason"],
                    "message": parts["message"]}}
            raise SidecarUnavailableError(
                "descriptive stats sidecar unavailable: "
                f"{_exc_name(exc)}") from exc
        if type(outcome) is not dict or "outcome" not in outcome:
            raise SidecarUnavailableError(
                "descriptive stats sidecar unavailable: "
                "malformed outcome")
        return {"ok": True, "result": dict.get(outcome, "outcome")}

    return transport


def _supervisor_transport(request: dict[str, Any]) -> dict[str, Any]:
    from src.dual_engine.computer import ensure_default_supervisor

    return sidecar_transport(ensure_default_supervisor())(request)


_default_client: DescriptiveStatsClient | None = None


def default_client() -> DescriptiveStatsClient:
    """Default client on the one supervised sidecar (shared with the
    other dual-engine cores; no second supervisor, no one-shot
    default). Node missing / sidecar down raises and the
    statistics call fails loudly -- never a fabricated summary."""
    global _default_client
    if _default_client is None:
        from src.dual_engine.computer import default_supervisor

        _default_client = DescriptiveStatsClient(
            _supervisor_transport, supervisor=default_supervisor())
    return _default_client


def default_ts_core_path() -> Path:
    override = (
        os.environ.get("JARVIS_DUAL_ENGINE_DESCRIPTIVE_STATS_TS_CORE") or ""
    ).strip()
    if override:
        return Path(override)
    return CORE_PATH


def oneshot_client() -> DescriptiveStatsClient:
    """Explicit one-shot test transport against the in-repo TS core."""
    return DescriptiveStatsClient(node_oneshot_transport(default_ts_core_path()))
