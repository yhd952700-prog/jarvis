"""Python calling contract for the dual-engine skill package core.

Single-authority split (Hughes dual-engine ruling, 2026-12-19):
- Skill-package install-plan judgement (entry path normalization,
  Windows reserved/unsafe names, suffix whitelist/blocklist,
  entry/per-file/total limits, duplicate/clash refusal, single-file
  and upload classification) lives ONLY in the TypeScript core
  ``sidecar/src/skill-package-plan.ts``, ported from OpenMausBot
  (Apache-2.0, Copyright 2026 Milind Soni and OpenMausBot
  contributors, commit a6a2b8b4fdf373ea6032f90d59f5c62b00feaa11,
  electron/skill-folder-plan.mjs; directory licence: root LICENSE
  Apache-2.0, LICENSING.md states everything outside enterprise/
  is Apache-2.0 -- enterprise/ never read or used -- root NOTICE
  covers the tree). This module deliberately does NOT reimplement
  any of those rules -- the former Python judgement in
  ``src/gateway/skill_install.py`` was deleted when this contract
  landed; that module is now the adapter over this client.
- Python owns archive/directory reading, filesystem link checks,
  extraction and streaming byte counters only. It passes an entry
  skeleton (raw name, kind, declared size) in and enforces the
  limits the TS plan returns while writing, so a lying zip header
  is caught by actual streamed bytes. Counting is enforcement,
  not a second judgement.
- If no transport is available the caller must fail closed: the
  adapter raises and ``src.gateway.skill_install`` maps it to
  ``SkillPackageCoreError`` (503) -- never a fabricated plan and
  no Python fallback decision path when the core is down.

Space: skill-install callers are principal-scoped and carry no
real ``space_id``; an explicitly unbound call uses the existing
``global_legacy`` bucket (src/ai/runtime_scope.py GLOBAL_SPACE)
as its envelope, mirroring skill-draft. A caller with a real
Space passes it. The signed envelope and params space must match,
and the TS core refuses a payload space that disagrees with the
envelope. The bucket grants nothing.

Transport is injected like the other cores: the persistent sidecar
host supplies IPC method ``skill.package``; the default client is
supervisor-backed (the one supervised sidecar, shared with the
computer/security/budget/account-email/member-policy/
message-pages/skill-draft cores). ``node_oneshot_transport``
remains an explicit test transport only."""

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
    "package_limits", "plan_package_entries", "plan_single_file",
    "classify_upload",
})

CORE_PATH = sidecar_core_path("skill-package-plan.ts")


class SkillPackageContractError(CoreContractError):
    """Contract/transport failure. Fail closed on any of these."""


class SkillPackageRefusalError(SkillPackageContractError, CoreRefusalError):
    """The TS skill package core refused; ``reason`` is machine-readable."""


_SPEC = CoreContract(
    label="skill package",
    ipc_method="skill.package",
    ts_error_name="SkillPackageError",
    methods=METHODS,
    contract_error=SkillPackageContractError,
    refusal_error=SkillPackageRefusalError,
    core_path=CORE_PATH,
    env_var="JARVIS_DUAL_ENGINE_SKILL_PACKAGE_TS_CORE",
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


class SkillPackageClient(CoreClient):
    """Typed-ish facade over the contract; every call is one dispatch."""

    SPEC = _SPEC


def sidecar_transport(sidecar: Any) -> Transport:
    """Adapt the single sidecar supervisor/client to the envelope
    (IPC ``skill.package``); see contract.sidecar_transport."""
    return _sidecar_transport(_SPEC, sidecar)


def _supervisor_transport(request: dict[str, Any]) -> dict[str, Any]:
    return supervisor_transport(_SPEC, request)


_default_client: SkillPackageClient | None = None


def default_client() -> SkillPackageClient:
    """Default client on the one supervised sidecar; fail closed."""
    global _default_client
    if _default_client is None:
        _default_client = make_default_client(
            _SPEC, SkillPackageClient, _supervisor_transport)
    return _default_client


def default_ts_core_path() -> Path:
    return _default_ts_core_path(_SPEC)


def oneshot_client() -> SkillPackageClient:
    """Explicit one-shot test transport against the in-repo TS core."""
    return _oneshot_client(_SPEC, SkillPackageClient)
