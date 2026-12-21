"""Python calling contract for the dual-engine skill draft core.

Single-authority split (Hughes dual-engine ruling, 2026-12-19):
- Skill-draft judgement (SKILL.md frontmatter validation rules,
  the seven risk-scan patterns, approve/reject state rules) lives
  ONLY in the TypeScript core ``sidecar/src/skill-draft.ts``,
  ported from Hermes Agent (MIT, Copyright (c) 2025 Nous Research,
  commit f475d8c5e7f7a21dfeaa53317d5c4215e6bcc785,
  tools/skill_manager_tool.py; directory licence: repository root
  LICENSE is MIT and covers tools/, no enterprise/ee paths, no
  upstream root NOTICE at the pinned commit). This module
  deliberately does NOT reimplement any of those rules -- the
  former Python judgement in
  ``src/integrations/hermes/skill_draft.py`` was deleted when this
  contract landed; that module is now the adapter over this client.
- Python owns YAML syntax parsing only (PyYAML, the same YAML
  authority as gateway/skill_import.split_frontmatter): it passes
  the raw name/description shape plus the YAML error class in, and
  mints draft IDs / the content hash after the core validates.
  Shape extraction and identity minting are not judgements.
- If no transport is available the caller must fail closed: the
  adapter raises and ``src.integrations.hermes.skill_draft`` maps
  it to ``SkillDraftCoreError`` (503) -- never a fabricated clean
  scan, valid document or approval, and no Python fallback
  decision path when the core is down.

Space: skill-draft callers (draft chain, install preview, staged
skills) are principal-scoped and carry no real ``space_id``; an
explicitly unbound call uses the existing ``global_legacy`` bucket
(src/ai/runtime_scope.py GLOBAL_SPACE) as its envelope, mirroring
message-pages. A caller with a real Space passes it. The signed
envelope and params space must match, and the TS core refuses a
payload space that disagrees with the envelope. The bucket grants
nothing: visibility was decided by the caller before this core is
invoked.

Transport is injected like the other cores: the persistent sidecar
host supplies IPC method ``skill.draft``; the default client is
supervisor-backed (the one supervised sidecar, shared with the
computer/security/budget/account-email/member-policy/message-pages
cores). ``node_oneshot_transport`` remains an explicit test
transport only."""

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
    "parse_skill_markdown", "scan_skill_text", "validate_skill_draft",
    "approve_skill_draft", "reject_skill_draft",
})

CORE_PATH = sidecar_core_path("skill-draft.ts")


class SkillDraftContractError(CoreContractError):
    """Contract/transport failure. Fail closed on any of these."""


class SkillDraftRefusalError(SkillDraftContractError, CoreRefusalError):
    """The TS skill draft core refused; ``reason`` is machine-readable."""


_SPEC = CoreContract(
    label="skill draft",
    ipc_method="skill.draft",
    ts_error_name="SkillDraftError",
    methods=METHODS,
    contract_error=SkillDraftContractError,
    refusal_error=SkillDraftRefusalError,
    core_path=CORE_PATH,
    env_var="JARVIS_DUAL_ENGINE_SKILL_DRAFT_TS_CORE",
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


class SkillDraftClient(CoreClient):
    """Typed-ish facade over the contract; every call is one dispatch."""

    SPEC = _SPEC


def sidecar_transport(sidecar: Any) -> Transport:
    """Adapt the single sidecar supervisor/client to the envelope
    (IPC ``skill.draft``); see contract.sidecar_transport."""
    return _sidecar_transport(_SPEC, sidecar)


def _supervisor_transport(request: dict[str, Any]) -> dict[str, Any]:
    return supervisor_transport(_SPEC, request)


_default_client: SkillDraftClient | None = None


def default_client() -> SkillDraftClient:
    """Default client on the one supervised sidecar; fail closed."""
    global _default_client
    if _default_client is None:
        _default_client = make_default_client(
            _SPEC, SkillDraftClient, _supervisor_transport)
    return _default_client


def default_ts_core_path() -> Path:
    return _default_ts_core_path(_SPEC)


def oneshot_client() -> SkillDraftClient:
    """Explicit one-shot test transport against the in-repo TS core."""
    return _oneshot_client(_SPEC, SkillDraftClient)
