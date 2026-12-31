"""Python calling contract for the dual-engine search fusion core.

Single-authority split (Hughes dual-engine ruling, 2026-12-19):
- Hybrid-search reciprocal-rank fusion judgement (vector
  list 1/(k+rank), lexical list weight/(k+rank) with
  weight in (0, 1], rrf_k validation, duplicate
  accumulation, (-score, id) ordering; plain multi-list
  RRF with no k validation) lives ONLY in the TypeScript
  core ``sidecar/src/search-fusion.ts``, validator
  judgement form after Paperclip (MIT, commit
  76e93e69032b5e95ea6023fbfba7c8f02b5ffb77,
  packages/shared/src/validators/*; packages/shared/package.json
  declares MIT, covered by the repository root LICENSE (MIT),
  no upstream root NOTICE, no enterprise/ee/AGPL/BSL/SSPL
  paths). This module deliberately does NOT reimplement any
  of those rules -- the former Python judgements in
  ``src/common/backend_suggest_a.py`` (weighted) and
  ``src/knowledge/vector_store.py`` (plain) were deleted
  when this contract landed; those modules are now thin
  adapters over ``judge_fusion`` below (chunk ids stay
  Python single truth; only typed facts -- identity-encoded
  chunk codes with sort ranks, numeric value facts for
  rrf_k and lexical weights -- cross IPC, never a chunk
  id, document text or credential).
- If no transport is available the caller must fail closed:
  the call raises and no Python fallback decision path runs
  when the core is down -- no fusion ordering is fabricated.

Space: calls travel under the caller's Space when one is
bound (hybrid search passes its space_id), else the
existing ``global_legacy`` bucket, mirroring the other
judgement cores. The signed envelope and params space must
match, and the TS core refuses a payload ``space_id`` /
``search_fusion_space_id`` that disagrees. The bucket
grants nothing.

Transport is injected like the other cores: the persistent
sidecar host supplies IPC method ``search.fusion``; the
default client is supervisor-backed (the one supervised
sidecar). ``node_oneshot_transport`` remains an explicit
test transport only.
"""
from __future__ import annotations

import math
import os
import re
from collections.abc import Iterable, Mapping
from pathlib import Path
from typing import Any
from src.common.money_amount import decimal_of_int as _decimal_of_int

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

METHODS = frozenset({"judge"})

CORE_PATH = (
    Path(__file__).resolve().parents[2]
    / "sidecar"
    / "src"
    / "search-fusion.ts"
)


class SearchFusionContractError(ComputerContractError):
    """Contract/transport failure. Fail closed on any of these."""


class SearchFusionRefusalError(SearchFusionContractError):
    """The TS search fusion core refused; ``reason`` is readable."""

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
        raise SearchFusionContractError(
            f"unknown search fusion method: {method}")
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
    message = str(error.get("message") or "search fusion core refused")
    reason = error.get("reason")
    if name == "SearchFusionCoreError" and isinstance(reason, str) and reason:
        raise SearchFusionRefusalError(reason, message)
    raise SearchFusionContractError(f"{name}: {message}")


class SearchFusionClient:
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
                f"search fusion sidecar unavailable: {exc}") from exc
        return unwrap_response(response)


def sidecar_transport(sidecar: Any) -> Transport:
    """Adapt the single sidecar supervisor/client to the envelope:
    IPC ``search.fusion`` with op = judge method.
    A TS refusal is mapped back to the envelope; transport
    failure raises and the caller fails closed — never a local
    decision."""

    def transport(request: dict[str, Any]) -> dict[str, Any]:
        space_id = str(request.get("space_id") or "")
        if not space_id:
            raise SidecarUnavailableError(
                "search fusion op has no IPC envelope without a Space"
            )
        try:
            outcome = sidecar.call(
                "search.fusion",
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
            if match and match.group(1) == "SearchFusionCoreError":
                return {"ok": False, "error": {
                    "name": "SearchFusionCoreError",
                    "reason": match.group(2),
                    "message": match.group(3)}}
            raise SidecarUnavailableError(
                f"search fusion sidecar unavailable: {message}") from exc
        return {"ok": True, "result": outcome["outcome"]}

    return transport


def _supervisor_transport(request: dict[str, Any]) -> dict[str, Any]:
    from src.dual_engine.computer import ensure_default_supervisor

    return sidecar_transport(ensure_default_supervisor())(request)


_default_client: SearchFusionClient | None = None


def default_client() -> SearchFusionClient:
    """Default client on the one supervised sidecar (shared with the
    other dual-engine cores; no second supervisor, no one-shot
    default). Node missing / sidecar down raises and the
    call fails loudly -- never a fabricated fusion ordering."""
    global _default_client
    if _default_client is None:
        from src.dual_engine.computer import default_supervisor

        _default_client = SearchFusionClient(
            _supervisor_transport, supervisor=default_supervisor())
    return _default_client


def default_ts_core_path() -> Path:
    override = (
        os.environ.get("JARVIS_DUAL_ENGINE_SEARCH_FUSION_TS_CORE") or ""
    ).strip()
    if override:
        return Path(override)
    return CORE_PATH


def oneshot_client() -> SearchFusionClient:
    """Explicit one-shot test transport against the in-repo TS core."""
    return SearchFusionClient(node_oneshot_transport(default_ts_core_path()))


# ---------------------------------------------------------------------------
# Adapter: identity-encode chunk ids, typed numeric facts only.
# No fusion formula lives here; ordering/scores/errors are the
# TS core's verdict, decoded back to chunk ids locally.
# ---------------------------------------------------------------------------


def _fact(value: Any) -> dict[str, Any]:
    """Shape conversion: Python value -> typed fact, no judgement.

    Exact types only, bounded payloads (dashboard/push
    precedent): evil subclass hooks never run, giant
    int/string payloads read "other" for the TS core to
    refuse fail-closed instead of echoing across IPC.
    """
    if value is None:
        return {"kind": "null", "value": None, "truthy": False}
    if type(value) is bool:
        return {"kind": "bool", "value": value, "truthy": value}
    if type(value) is int:
        if abs(value) > 10 ** 40:
            return {"kind": "other", "value": None, "truthy": True}
        return {"kind": "int", "value": _decimal_of_int(value),
                "truthy": value != 0}
    if type(value) is float:
        if math.isfinite(value):
            payload: Any = value
        else:
            payload = "nan" if math.isnan(value) else (
                "inf" if value > 0 else "-inf")
        return {"kind": "float", "value": payload,
                "truthy": value != 0.0}
    if type(value) is str:
        if len(value) > 256:
            return {"kind": "other", "value": None,
                    "truthy": bool(value)}
        return {"kind": "string", "value": value, "truthy": bool(value)}
    if type(value) in (bytes, bytearray):
        if len(value) > 256:
            return {"kind": "other", "value": None, "truthy": True}
        return {"kind": "bytes",
                "value": bytes(value).decode("latin-1"),
                "truthy": bool(value)}
    if type(value) in (list, tuple, dict, set, frozenset):
        return {"kind": "other", "value": None,
                "truthy": len(value) > 0}
    return {"kind": "other", "value": None, "truthy": True}


_ERROR_CLASSES = {
    "ValueError": ValueError,
    "TypeError": TypeError,
    "OverflowError": OverflowError,
    "ZeroDivisionError": ZeroDivisionError,
}


def judge_fusion(
    mode: str,
    lists: list[Iterable[Any]],
    rrf_k: Any,
    *,
    space_id: str | None = None,
) -> list[tuple[Any, float]]:
    """Encode, judge in the TS core, decode. Fail closed.

    ``weighted``: lists = [vector ids, lexical (id, weight)
    pairs]. ``plain``: lists = ranked id lists. Malformed
    lexical pairs / unhashable ids are encoded as error
    markers so the core raises the same Python error class
    at the same position the deleted Python loop did
    (after rrf_k validation / weight validation).
    """
    names: list[Any] = []
    codes: dict[Any, int] = {}

    def code_of(chunk_id: Any) -> int:
        if chunk_id not in codes:
            codes[chunk_id] = len(names)
            names.append(chunk_id)
        return codes[chunk_id]

    encoded_lists: list[list[dict[str, Any]]] = []
    for li, ranked in enumerate(lists):
        encoded: list[dict[str, Any]] = []
        for entry in ranked:
            if mode == "weighted" and li == 1:
                try:
                    chunk_id, weight = entry
                except (TypeError, ValueError) as exc:
                    encoded.append({
                        "code": -1, "rank": 0,
                        "error": type(exc).__name__,
                        "error_stage": "entry",
                    })
                    continue
                try:
                    code = code_of(chunk_id)
                except TypeError:
                    encoded.append({
                        "code": -1, "rank": 0,
                        "error": "TypeError",
                        "error_stage": "after_weight",
                        "weight": _fact(weight),
                    })
                    continue
                encoded.append({"code": code, "weight": _fact(weight)})
            else:
                try:
                    code = code_of(entry)
                except TypeError:
                    encoded.append({
                        "code": -1, "rank": 0,
                        "error": "TypeError",
                        "error_stage": "entry",
                    })
                    continue
                encoded.append({"code": code})
        encoded_lists.append(encoded)
    # Tie-break is chunk-id string order; ids are strings on
    # the typed surface (non-string ids sort by str() rank,
    # registered outside the typed surface).
    if all(isinstance(name, str) for name in names):
        rank = {name: i for i, name in enumerate(sorted(names))}
    else:
        rank = {name: i for i, name in
                enumerate(sorted(names, key=lambda n: str(n)))}
    for encoded in encoded_lists:
        for entry in encoded:
            if entry["code"] >= 0:
                entry["rank"] = rank[names[entry["code"]]]
    verdict = default_client().call(
        "judge", envelope_space_id(space_id), {
            "mode": mode,
            "rrf_k": _fact(rrf_k),
            "lists": encoded_lists,
        })
    error = verdict.get("error")
    if error:
        raise _ERROR_CLASSES.get(error, ValueError)(
            verdict.get("message") or f"search fusion failed: {error}")
    return [(names[item["code"]], float(item["score"]))
            for item in verdict["items"]]
