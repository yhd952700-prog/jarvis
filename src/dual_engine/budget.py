"""Python calling contract for the dual-engine budget policy core.

Single-authority split (Hughes dual-engine ruling, 2026-12-19):
- Budget judgement (policy validation bounds, window bounds,
  status/threshold/unpriced evaluation, incident suggestion,
  recommended action, incident-resolution validation, USD->micro
  conversion) lives ONLY in the TypeScript core
  ``sidecar/src/budget-policy.ts``, ported from Paperclip (MIT,
  commit 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77). This module
  deliberately does NOT reimplement any of those rules — the former
  Python engine in ``src/integrations/paperclip/budget_policy.py``
  was deleted when this contract landed; that module is now a
  shape/adapter layer over this client.
- Python owns persistence, approval creation and Space membership;
  it passes a policy snapshot in and stores/acts on the verdict.
  Amounts cross the wire as decimal strings so 10**18-scale
  token/micro amounts never lose precision in JSON.
- If no transport is available the caller must fail closed; there
  is no Python fallback decision path here. A budget verdict is
  never fabricated (in particular never a silent "ok") when the
  core is down.

Space: a policy with an explicit ``space_id`` is judged under that
Space; an explicitly unbound policy (``space_id`` "") uses the
existing ``global_legacy`` bucket (src/ai/runtime_scope.py
GLOBAL_SPACE) as its envelope, mirroring routines. The signed
envelope and params space must match, and the TS core refuses a
policy space that disagrees with the envelope.

Transport is injected like the other cores: the persistent sidecar
host supplies IPC method ``budget.policy``; the default client is
supervisor-backed (the one supervised sidecar, shared with the
computer/security cores). ``node_oneshot_transport`` remains an
explicit test transport only."""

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

METHODS = frozenset(
    {
        "validate_policy",
        "evaluate",
        "evaluate_usd",
        "window_bounds",
        "validate_incident_resolution",
        "usd_to_micro",
    }
)

CORE_PATH = sidecar_core_path("budget-policy.ts")


class BudgetContractError(CoreContractError):
    """Contract/transport failure. Fail closed on any of these."""


class BudgetRefusalError(BudgetContractError, CoreRefusalError):
    """The TS budget core refused; ``reason`` is machine-readable."""


_SPEC = CoreContract(
    label="budget policy",
    ipc_method="budget.policy",
    ts_error_name="BudgetPolicyError",
    methods=METHODS,
    contract_error=BudgetContractError,
    refusal_error=BudgetRefusalError,
    core_path=CORE_PATH,
    env_var="JARVIS_DUAL_ENGINE_BUDGET_TS_CORE",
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


class BudgetClient(CoreClient):
    """Typed-ish facade over the contract; every call is one dispatch."""

    SPEC = _SPEC


def sidecar_transport(sidecar: Any) -> Transport:
    """Adapt the single sidecar supervisor/client to the envelope
    (IPC ``budget.policy``); see contract.sidecar_transport."""
    return _sidecar_transport(_SPEC, sidecar)


def _supervisor_transport(request: dict[str, Any]) -> dict[str, Any]:
    return supervisor_transport(_SPEC, request)


_default_client: BudgetClient | None = None


def default_client() -> BudgetClient:
    """Default client on the one supervised sidecar; fail closed."""
    global _default_client
    if _default_client is None:
        _default_client = make_default_client(
            _SPEC, BudgetClient, _supervisor_transport)
    return _default_client


def default_ts_core_path() -> Path:
    return _default_ts_core_path(_SPEC)


def oneshot_client() -> BudgetClient:
    """Explicit one-shot test transport against the in-repo TS core."""
    return _oneshot_client(_SPEC, BudgetClient)
