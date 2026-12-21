"""Python calling contract for the dual-engine probation gate core.

Single-authority split (Hughes dual-engine ruling, 2026-12-19):
- Bot probation / graduated-authority judgement (three states and
  levels, required approval streak, high-risk action kinds,
  allow/needs-approval/deny decisions and reasons, counter and
  promotion transitions, manual demotion streak reset, legacy
  record reads as promoted, history trim) lives ONLY in the
  TypeScript core ``sidecar/src/probation-gate.ts``, approval
  decision/validator form after Paperclip (MIT, commit
  76e93e69032b5e95ea6023fbfba7c8f02b5ffb77,
  packages/shared/src/validators/approval.ts and
  packages/db/src/schema/approvals.ts; packages/shared and
  packages/db package.json declare MIT, covered by the repository
  root LICENSE (MIT), no upstream root NOTICE, no
  enterprise/ee/AGPL/BSL/SSPL paths). This module deliberately
  does NOT reimplement any of those rules -- the former Python
  judgement in ``src/ai/probation.py`` was deleted when this
  contract landed; that module is now the adapter over this client
  (the Bot record and its probation field, approval workflow
  submit/decide, pending bookkeeping, history events, audit and
  persistence stay Python single truth; only state, counters,
  action kind/risk enums and pending entry statuses cross the IPC
  boundary -- never the bot key, action summary, approver or
  decision reason).
- If no transport is available the caller must fail closed: the
  adapter raises -- no action is allowed, no approval is submitted
  or counted, no Bot is created without its probation record, and
  no Python fallback decision path runs when the core is down.

Space: probation records carry no Space of their own (Space
isolation lives in the approval workflow layer), so calls travel
under the existing ``global_legacy`` bucket, mirroring intel
proposal. The signed envelope and params space must match, and the
TS core refuses a payload ``space_id`` / ``probation_space_id``
that disagrees. The bucket grants nothing.

Transport is injected like the other cores: the persistent
sidecar host supplies IPC method ``probation.gate``; the
default client is supervisor-backed (the one supervised sidecar).
``node_oneshot_transport`` remains an explicit test transport
only."""

from __future__ import annotations

from collections.abc import Mapping
from pathlib import Path
from typing import Any

from .computer import Transport
from .contract import (
    CoreClient,
    CoreContract,
    CoreContractError,
    CoreRefusalError,
    GLOBAL_SPACE,
    envelope_space_id,
    build_request as _build_request,
    default_ts_core_path as _default_ts_core_path,
    make_default_client,
    oneshot_client as _oneshot_client,
    sidecar_core_path,
    sidecar_transport as _sidecar_transport,
    supervisor_transport,
    unwrap_response as _unwrap_response,
)

# 公开再导出面：调用方/测试经本模块导入这两个名字（见 src/ai、
# src/intel、tests/test_dual_engine_*）；显式登记防误删。
_PUBLIC_RE_EXPORTS = (GLOBAL_SPACE, envelope_space_id)

METHODS = frozenset({
    "new_record", "legacy_record", "normalize", "classify",
    "authorize", "decide", "set_state", "state_view", "dispatch",
    "execute", "required_streak",
})

CORE_PATH = sidecar_core_path("probation-gate.ts")


class ProbationGateContractError(CoreContractError):
    """Contract/transport failure. Fail closed on any of these."""


class ProbationGateRefusalError(ProbationGateContractError, CoreRefusalError):
    """The TS probation gate core refused; ``reason`` is readable."""


_SPEC = CoreContract(
    label="probation gate",
    ipc_method="probation.gate",
    ts_error_name="ProbationGateError",
    methods=METHODS,
    contract_error=ProbationGateContractError,
    refusal_error=ProbationGateRefusalError,
    core_path=CORE_PATH,
    env_var="JARVIS_DUAL_ENGINE_PROBATION_GATE_TS_CORE",
)


def build_request(
    method: str,
    space_id: str,
    params: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Structural contract validation only; semantics are the TS core's."""
    return _build_request(_SPEC, method, space_id, params)


def unwrap_response(response: Mapping[str, Any]) -> Any:
    return _unwrap_response(_SPEC, response)


class ProbationGateClient(CoreClient):
    """Typed-ish facade over the contract; every call is one dispatch."""

    SPEC = _SPEC


def sidecar_transport(sidecar: Any) -> Transport:
    """Adapt the single sidecar supervisor/client to the envelope
    (IPC ``probation.gate``); see contract.sidecar_transport."""
    return _sidecar_transport(_SPEC, sidecar)


def _supervisor_transport(request: dict[str, Any]) -> dict[str, Any]:
    return supervisor_transport(_SPEC, request)


_default_client: ProbationGateClient | None = None


def default_client() -> ProbationGateClient:
    """Default client on the one supervised sidecar; fail closed."""
    global _default_client
    if _default_client is None:
        _default_client = make_default_client(
            _SPEC, ProbationGateClient, _supervisor_transport)
    return _default_client


def default_ts_core_path() -> Path:
    return _default_ts_core_path(_SPEC)


def oneshot_client() -> ProbationGateClient:
    """Explicit one-shot test transport against the in-repo TS core."""
    return _oneshot_client(_SPEC, ProbationGateClient)
