"""Python calling contract for the dual-engine vendor preset core.

Single-authority split (Hughes dual-engine ruling, 2026-12-19):
- Vendor preset validation judgement (no preset ever carries an
  api_key, https base_url with the built-in local-Ollama
  exception, built-in provider names must be supported protocol
  adapters, ids never duplicate across both tables, compat
  label/base_url/model keys, model names non-empty with the
  volcengine_ark exception) and runtime custom-preset
  registration planning (candidate normalisation, api_key /
  empty-id / built-in-duplicate refusal, merged-table
  validation, exact Chinese problem texts) live ONLY in the
  TypeScript core ``sidecar/src/vendor-preset.ts``, validator
  judgement form after Paperclip (MIT, commit
  76e93e69032b5e95ea6023fbfba7c8f02b5ffb77,
  packages/shared/src/validators/*; packages/shared/package.json
  declares MIT, covered by the repository root LICENSE (MIT), no
  upstream root NOTICE, no enterprise/ee/AGPL/BSL/SSPL paths).
  This module deliberately does NOT reimplement any of those
  rules -- the former Python judgement in
  ``src/ai/vendor_presets.py`` was deleted when this contract
  landed; that module is now the adapter over this client (the
  preset tables, custom overlay file reading/writing and the
  gateway endpoint stay Python single truth; preset ids, labels,
  base_urls and model names are public vendor metadata and cross
  the IPC boundary, while an api_key VALUE never does -- fact
  extraction sends key names only, so the no-key rule is judged
  on presence, never on a credential).
- If no transport is available the caller must fail closed: the
  adapter raises, validation fails loudly and registration is
  refused before any overlay write -- no problem list is
  fabricated and no Python fallback decision path runs when the
  core is down.

Space: the vendor preset registry is global, so calls travel
under the existing ``global_legacy`` bucket, mirroring license
assessment, version change and intel capability. The signed
envelope and params space must match, and the TS core refuses a
payload ``space_id`` / ``preset_space_id`` that disagrees. The
bucket grants nothing.

Transport is injected like the other cores: the persistent
sidecar host supplies IPC method ``vendor.preset``; the default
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

METHODS = frozenset({"validate", "register_plan"})

CORE_PATH = sidecar_core_path("vendor-preset.ts")


class VendorPresetContractError(CoreContractError):
    """Contract/transport failure. Fail closed on any of these."""


class VendorPresetRefusalError(VendorPresetContractError, CoreRefusalError):
    """The TS vendor preset core refused; ``reason`` is readable."""


_SPEC = CoreContract(
    label="vendor preset",
    ipc_method="vendor.preset",
    ts_error_name="VendorPresetError",
    methods=METHODS,
    contract_error=VendorPresetContractError,
    refusal_error=VendorPresetRefusalError,
    core_path=CORE_PATH,
    env_var="JARVIS_DUAL_ENGINE_VENDOR_PRESET_TS_CORE",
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


class VendorPresetClient(CoreClient):
    """Typed-ish facade over the contract; every call is one dispatch."""

    SPEC = _SPEC


def sidecar_transport(sidecar: Any) -> Transport:
    """Adapt the single sidecar supervisor/client to the envelope
    (IPC ``vendor.preset``); see contract.sidecar_transport."""
    return _sidecar_transport(_SPEC, sidecar)


def _supervisor_transport(request: dict[str, Any]) -> dict[str, Any]:
    return supervisor_transport(_SPEC, request)


_default_client: VendorPresetClient | None = None


def default_client() -> VendorPresetClient:
    """Default client on the one supervised sidecar; fail closed."""
    global _default_client
    if _default_client is None:
        _default_client = make_default_client(
            _SPEC, VendorPresetClient, _supervisor_transport)
    return _default_client


def default_ts_core_path() -> Path:
    return _default_ts_core_path(_SPEC)


def oneshot_client() -> VendorPresetClient:
    """Explicit one-shot test transport against the in-repo TS core."""
    return _oneshot_client(_SPEC, VendorPresetClient)
