"""Python calling contract for the dual-engine audit reconcile core.

Single-authority split (Hughes dual-engine ruling, 2026-12-19):
- Approval/audit reconciliation gap classification (missing,
  duplicate, mismatched or orphan decided events; missing
  expired/requested/card_created events; chain integrity and
  coverage holes; severities, messages, totals and counts) lives
  ONLY in the TypeScript core ``sidecar/src/audit-reconcile.ts``,
  approval decision/validator form after Paperclip (MIT, commit
  76e93e69032b5e95ea6023fbfba7c8f02b5ffb77,
  packages/shared/src/validators/approval.ts,
  packages/db/src/schema/approvals.ts; packages/shared and
  packages/db package.json license=MIT, root LICENSE MIT, no
  upstream root NOTICE, no enterprise/ee/AGPL/BSL/SSPL paths).
  This module deliberately does NOT reimplement any of those
  rules -- the former Python judgement in
  ``src/workflow/audit_reconciliation.py`` was deleted when this
  contract landed; that module is now the adapter over this
  client (store queries, event matching, chain verification
  execution and the report file stay Python single truth).
- If no transport is available the caller must fail closed: the
  adapter raises and the nightly reconciliation job fails loudly
  and retries -- never a fabricated zero-gap report and no Python
  fallback decision path when the core is down.

Space: the nightly reconciliation is global (all Spaces), so the
call travels under the existing ``global_legacy`` bucket,
mirroring routines; approval rows cross the boundary without
their ``space_id``. The signed envelope and params space must
match, and the TS core refuses a payload ``space_id`` /
``approval_space_id`` that disagrees. The bucket grants nothing.

Transport is injected like the other cores: the persistent
sidecar host supplies IPC method ``audit.reconcile``; the default
client is supervisor-backed (the one supervised sidecar).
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
    "reconcile",
})

CORE_PATH = sidecar_core_path("audit-reconcile.ts")


class AuditReconcileContractError(CoreContractError):
    """Contract/transport failure. Fail closed on any of these."""


class AuditReconcileRefusalError(AuditReconcileContractError, CoreRefusalError):
    """The TS audit reconcile core refused; ``reason`` is readable."""


_SPEC = CoreContract(
    label="audit reconcile",
    ipc_method="audit.reconcile",
    ts_error_name="AuditReconcileError",
    methods=METHODS,
    contract_error=AuditReconcileContractError,
    refusal_error=AuditReconcileRefusalError,
    core_path=CORE_PATH,
    env_var="JARVIS_DUAL_ENGINE_AUDIT_RECONCILE_TS_CORE",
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


class AuditReconcileClient(CoreClient):
    """Typed-ish facade over the contract; every call is one dispatch."""

    SPEC = _SPEC


def sidecar_transport(sidecar: Any) -> Transport:
    """Adapt the single sidecar supervisor/client to the envelope
    (IPC ``audit.reconcile``); see contract.sidecar_transport."""
    return _sidecar_transport(_SPEC, sidecar)


def _supervisor_transport(request: dict[str, Any]) -> dict[str, Any]:
    return supervisor_transport(_SPEC, request)


_default_client: AuditReconcileClient | None = None


def default_client() -> AuditReconcileClient:
    """Default client on the one supervised sidecar; fail closed."""
    global _default_client
    if _default_client is None:
        _default_client = make_default_client(
            _SPEC, AuditReconcileClient, _supervisor_transport)
    return _default_client


def default_ts_core_path() -> Path:
    return _default_ts_core_path(_SPEC)


def oneshot_client() -> AuditReconcileClient:
    """Explicit one-shot test transport against the in-repo TS core."""
    return _oneshot_client(_SPEC, AuditReconcileClient)
