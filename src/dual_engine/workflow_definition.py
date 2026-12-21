"""Python calling contract for the dual-engine workflow definition core.

Single-authority split (Hughes dual-engine ruling, 2026-12-19):
- Workflow definition judgement (node/edge/condition/trigger
  normalisation, branch constraints, Kahn DAG cycle check,
  parallel-branch approval refusal) lives ONLY in the TypeScript
  core ``sidecar/src/workflow-definition.ts``, validator form after
  Paperclip (MIT, Copyright (c) 2025 Paperclip AI, commit
  76e93e69032b5e95ea6023fbfba7c8f02b5ffb77,
  packages/shared/src/validators/*; root LICENSE MIT, no
  enterprise/ee/AGPL/BSL/SSPL paths). This module deliberately does
  NOT reimplement any of those rules -- the former Python judgement
  in ``src/workflow/definition.py`` was deleted when this contract
  landed; that module is now the adapter over this client (shape
  constants, graph query helpers, runtime condition evaluation over
  live variables, builtin template shape).
- If no transport is available the caller must fail closed: the
  adapter raises and ``src.workflow.definition`` maps it to
  ``DefinitionError`` 503 -- never a fabricated definition and no
  Python fallback decision path when the core is down.

Space: definition callers are principal-scoped and carry no real
``space_id``; an explicitly unbound call uses the existing
``global_legacy`` bucket as its envelope, mirroring skill-package.
A caller with a real Space passes it. The signed envelope and
params space must match, and the TS core refuses a payload /
definition / variables space that disagrees with the envelope.
The bucket grants nothing.

Transport is injected like the other cores: the persistent sidecar
host supplies IPC method ``workflow.definition``; the default
client is supervisor-backed (the one supervised sidecar).
``node_oneshot_transport`` remains an explicit test transport only."""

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
    "normalise_definition",
})

CORE_PATH = sidecar_core_path("workflow-definition.ts")


class WorkflowDefinitionContractError(CoreContractError):
    """Contract/transport failure. Fail closed on any of these."""


class WorkflowDefinitionRefusalError(WorkflowDefinitionContractError, CoreRefusalError):
    """The TS workflow definition core refused; ``reason`` is machine-readable."""


_SPEC = CoreContract(
    label="workflow definition",
    ipc_method="workflow.definition",
    ts_error_name="WorkflowDefinitionError",
    methods=METHODS,
    contract_error=WorkflowDefinitionContractError,
    refusal_error=WorkflowDefinitionRefusalError,
    core_path=CORE_PATH,
    env_var="JARVIS_DUAL_ENGINE_WORKFLOW_DEFINITION_TS_CORE",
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


class WorkflowDefinitionClient(CoreClient):
    """Typed-ish facade over the contract; every call is one dispatch."""

    SPEC = _SPEC


def sidecar_transport(sidecar: Any) -> Transport:
    """Adapt the single sidecar supervisor/client to the envelope
    (IPC ``workflow.definition``); see contract.sidecar_transport."""
    return _sidecar_transport(_SPEC, sidecar)


def _supervisor_transport(request: dict[str, Any]) -> dict[str, Any]:
    return supervisor_transport(_SPEC, request)


_default_client: WorkflowDefinitionClient | None = None


def default_client() -> WorkflowDefinitionClient:
    """Default client on the one supervised sidecar; fail closed."""
    global _default_client
    if _default_client is None:
        _default_client = make_default_client(
            _SPEC, WorkflowDefinitionClient, _supervisor_transport)
    return _default_client


def default_ts_core_path() -> Path:
    return _default_ts_core_path(_SPEC)


def oneshot_client() -> WorkflowDefinitionClient:
    """Explicit one-shot test transport against the in-repo TS core."""
    return _oneshot_client(_SPEC, WorkflowDefinitionClient)
