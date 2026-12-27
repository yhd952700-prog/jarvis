"""Python calling contract for the dual-engine evidence chain core.

Single-authority split (Hughes dual-engine ruling, 2026-12-19):
- Deep-research evidence judgement (source trust-tier
  classification by host/provider, claim guard: no valid
  evidence never supported, numeric value must appear
  verbatim in a valid excerpt, same-topic differing values
  conflict side by side, run status and counts) lives ONLY
  in the TypeScript core ``sidecar/src/evidence-chain.ts``,
  validator judgement form after Paperclip (MIT, commit
  76e93e69032b5e95ea6023fbfba7c8f02b5ffb77,
  packages/shared/src/validators/*; packages/shared/package.json
  declares MIT, covered by the repository root LICENSE (MIT),
  no upstream root NOTICE, no enterprise/ee/AGPL/BSL/SSPL
  paths). This module deliberately does NOT reimplement any
  of those rules -- the former Python judgements in
  ``src/ai/evidence_chain.py`` (classify_tier, evaluate_claims,
  the record_run status branch and the scholarly-source
  hard-coded tiers) were deleted when this contract landed;
  that module is now a thin adapter over ``judge_evidence``
  below (claim text, excerpts, values, topics, URLs and ids
  stay Python single truth; only typed facts -- hostname
  without path/query/credential, provider name, per-source
  valid/stance/excerpt-contains-value booleans,
  identity-encoded topic/value codes with value sort ranks
  -- cross IPC, never claim or excerpt text or a credential).
- If no transport is available the caller must fail closed:
  the call raises and no Python fallback decision path runs
  when the core is down -- no evidence verdict is fabricated.

Space: calls travel under the caller's Space when one is
bound (record_run passes its space_id), else the existing
``global_legacy`` bucket, mirroring the other judgement
cores. The signed envelope and params space must match,
and the TS core refuses a payload ``space_id`` /
``evidence_chain_space_id`` that disagrees. The bucket
grants nothing.

Transport is injected like the other cores: the persistent
sidecar host supplies IPC method ``evidence.chain``; the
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

from .computer import (
    ComputerContractError,
    SidecarUnavailableError,
    Transport,
    node_oneshot_transport,
    require_space_id,
)
from src.common.evidence_value import (
    evidence_envelope_space,
    evidence_error_parts,
    evidence_facts_or_none,
    evidence_method_or_none,
    evidence_params_or_none,
    evidence_verdict_or_none,
)
from src.common.failure_value import failure_space_or_none

#: Envelope bucket for explicitly unbound calls; mirrors
#: src.ai.runtime_scope.GLOBAL_SPACE without importing the AI layer.
GLOBAL_SPACE = "global_legacy"

METHODS = frozenset({"judge"})

CORE_PATH = (
    Path(__file__).resolve().parents[2]
    / "sidecar"
    / "src"
    / "evidence-chain.ts"
)


class EvidenceChainContractError(ComputerContractError):
    """Contract/transport failure. Fail closed on any of these."""


class EvidenceChainRefusalError(EvidenceChainContractError):
    """The TS evidence chain core refused; ``reason`` is readable."""

    def __init__(self, reason: str, message: str):
        parts = evidence_error_parts(
            {"reason": reason, "message": message})
        self.reason = parts["reason"] or "unknown_method"
        super().__init__(parts["message"])


def envelope_space_id(space_id: Any) -> str:
    """Envelope Space for a call: explicit space, else global bucket."""
    return evidence_envelope_space(space_id)


def build_request(
    method: str,
    space_id: str,
    params: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Structural contract validation only; semantics are the TS core's."""
    judged_method = evidence_method_or_none(method, METHODS)
    if judged_method is None:
        raise EvidenceChainContractError(
            "unknown evidence chain method")
    judged_params = evidence_params_or_none(params)
    if judged_params is None:
        raise EvidenceChainContractError(
            "evidence chain params must be a mapping")
    return {
        "method": judged_method,
        "space_id": require_space_id(failure_space_or_none(space_id)),
        "params": judged_params,
    }


def unwrap_response(response: Mapping[str, Any]) -> Any:
    if not isinstance(response, Mapping):
        raise EvidenceChainContractError(
            "evidence chain core returned a malformed response")
    if response.get("ok") is True:
        return response.get("result")
    parts = evidence_error_parts(response.get("error"))
    if parts["name"] == "EvidenceChainCoreError" and parts["reason"]:
        raise EvidenceChainRefusalError(
            parts["reason"], parts["message"])
    raise EvidenceChainContractError(
        f"{parts['name']}: {parts['message']}")


class EvidenceChainClient:
    """Typed-ish facade over the contract; every call is one dispatch."""

    def __init__(self, transport: Transport, *, supervisor: Any = None):
        self._transport = transport
        self.supervisor = supervisor

    def call(
        self, method: str, space_id: str, params: Mapping[str, Any] | None = None
    ) -> Any:
        request = build_request(method, space_id, params)
        if not callable(self._transport):
            raise SidecarUnavailableError(
                "evidence chain sidecar unavailable: no transport")
        try:
            response = self._transport(request)
        except ComputerContractError:
            raise
        except Exception as exc:  # transport boundary: fail closed, typed
            raise SidecarUnavailableError(
                "evidence chain sidecar unavailable: "
                f"{type(exc).__name__}") from exc
        return unwrap_response(response)


def sidecar_transport(sidecar: Any) -> Transport:
    """Adapt the single sidecar supervisor/client to the envelope:
    IPC ``evidence.chain`` with op = judge method.
    A TS refusal is mapped back to the envelope; transport
    failure raises and the caller fails closed — never a local
    decision."""

    def transport(request: dict[str, Any]) -> dict[str, Any]:
        if not isinstance(request, Mapping):
            raise SidecarUnavailableError(
                "evidence chain op has no IPC envelope without a Space"
            )
        space_id = failure_space_or_none(request.get("space_id"))
        if not space_id:
            raise SidecarUnavailableError(
                "evidence chain op has no IPC envelope without a Space"
            )
        judged_method = evidence_method_or_none(
            request.get("method"), METHODS)
        judged_params = evidence_params_or_none(request.get("params"))
        if judged_method is None or judged_params is None:
            raise SidecarUnavailableError(
                "evidence chain op is malformed")
        try:
            outcome = sidecar.call(
                "evidence.chain",
                {
                    "space_id": space_id,
                    "op": judged_method,
                    "payload": judged_params,
                },
                space_id=space_id,
            )
        except Exception as exc:  # map typed refusal back to envelope
            raw_message = getattr(exc, "message", exc)
            message = raw_message if isinstance(raw_message, str) \
                else type(exc).__name__
            match = re.match(r"^(\w+)(?:\[([^\]]+)\])?: (.*)$", message, re.S)
            if match and match.group(1) == "EvidenceChainCoreError":
                return {"ok": False, "error": {
                    "name": "EvidenceChainCoreError",
                    "reason": match.group(2),
                    "message": match.group(3)}}
            raise SidecarUnavailableError(
                "evidence chain sidecar unavailable: "
                f"{type(exc).__name__}") from exc
        if not isinstance(outcome, Mapping) or "outcome" not in outcome:
            raise SidecarUnavailableError(
                "evidence chain sidecar returned a malformed outcome")
        return {"ok": True, "result": outcome["outcome"]}

    return transport


def _supervisor_transport(request: dict[str, Any]) -> dict[str, Any]:
    from src.dual_engine.computer import ensure_default_supervisor

    return sidecar_transport(ensure_default_supervisor())(request)


_default_client: EvidenceChainClient | None = None


def default_client() -> EvidenceChainClient:
    """Default client on the one supervised sidecar (shared with the
    other dual-engine cores; no second supervisor, no one-shot
    default). Node missing / sidecar down raises and the
    call fails loudly -- never a fabricated fusion ordering."""
    global _default_client
    if _default_client is None:
        from src.dual_engine.computer import default_supervisor

        _default_client = EvidenceChainClient(
            _supervisor_transport, supervisor=default_supervisor())
    return _default_client


def default_ts_core_path() -> Path:
    override = (
        os.environ.get("JARVIS_DUAL_ENGINE_EVIDENCE_CHAIN_TS_CORE") or ""
    ).strip()
    if override:
        return Path(override)
    return CORE_PATH


def oneshot_client() -> EvidenceChainClient:
    """Explicit one-shot test transport against the in-repo TS core."""
    return EvidenceChainClient(node_oneshot_transport(default_ts_core_path()))


# ---------------------------------------------------------------------------
# Adapter: identity-encode topics/values, typed facts only.
# No tier/guard/conflict/run-status rule lives here; the
# verdict is the TS core's, decoded back locally. Guard-note
# text that embeds the raw value is rendered by the caller
# from guard_kind so the value itself never crosses IPC.
# ---------------------------------------------------------------------------

def judge_evidence(
    sources: list[dict[str, Any]],
    claims: list[dict[str, Any]],
    *,
    space_id: str | None = None,
) -> dict[str, Any]:
    """Encode, judge in the TS core, decode. Fail closed.

    ``sources``: [{host, provider}] tier facts, verdict
    ``tiers`` aligns by index. ``claims``: [{topic, value,
    sources: [{valid, stance, excerpt_contains_value}]}]
    where topic/value are already-normalized identity
    strings (value "" means no value); verdict claims /
    conflicts / counts / run_status decode topic and value
    back to those identity strings.
    """
    facts = evidence_facts_or_none(sources, claims)
    if facts is None:
        raise EvidenceChainContractError(
            "evidence chain facts are malformed")
    sources, claims = facts
    topics: list[str] = []
    topic_codes: dict[str, int] = {}
    values: list[str] = []
    value_codes: dict[str, int] = {}

    def code_of(table: dict[str, int], names: list[str], name: str) -> int:
        if name not in table:
            table[name] = len(names)
            names.append(name)
        return table[name]

    encoded_claims: list[dict[str, Any]] = []
    for claim in claims:
        value = claim["value"]
        encoded_claims.append({
            "topic_code": code_of(topic_codes, topics, claim["topic"]),
            "has_value": bool(value),
            "value_code": code_of(value_codes, values, value) if value else -1,
            "value_rank": 0,
            "sources": [
                {
                    "valid": source["valid"],
                    "stance": source["stance"],
                    "excerpt_contains_value":
                        source["excerpt_contains_value"],
                }
                for source in claim["sources"]
            ],
        })
    # Conflict values sort by normalized value string order.
    rank = {name: i for i, name in enumerate(sorted(values))}
    for encoded, claim in zip(encoded_claims, claims, strict=True):
        if claim["value"]:
            encoded["value_rank"] = rank[claim["value"]]
    verdict = evidence_verdict_or_none(
        default_client().call(
            "judge", envelope_space_id(space_id), {
                "sources": sources,
                "claims": encoded_claims,
            }),
        sources, claims, topics, values)
    if verdict is None:
        raise EvidenceChainContractError(
            "evidence chain core returned a malformed verdict")
    return {
        "tiers": list(verdict["tiers"]),
        "claims": [dict(row) for row in verdict["claims"]],
        "conflicts": [
            {
                "topic": topics[group["topic_code"]],
                "values": [
                    {"value": values[entry["value_code"]],
                     "claim_indices": list(entry["claim_indices"])}
                    for entry in group["values"]
                ],
            }
            for group in verdict["conflicts"]
        ],
        "counts": dict(verdict["counts"]),
        "run_status": verdict["run_status"],
        "run_reason": verdict["run_reason"],
    }
