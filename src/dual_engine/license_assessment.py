"""Python calling contract for the dual-engine license assessment core.

Single-authority split (Hughes dual-engine ruling, 2026-12-19):
- Licence judgement (restrictive-first LICENSE text detection,
  evidence phrase, raw SHA-256, runtime blacklist, non-OSI refusal,
  copyleft note obligation, unknown refusal, exact reason texts)
  lives ONLY in the TypeScript core
  ``sidecar/src/license-assessment.ts``, validator judgement form
  after Paperclip (MIT, commit
  76e93e69032b5e95ea6023fbfba7c8f02b5ffb77,
  packages/shared/src/validators/*; packages/shared/package.json
  declares MIT, covered by the repository root LICENSE (MIT), no
  upstream root NOTICE, no enterprise/ee/AGPL/BSL/SSPL paths).
  This module deliberately does NOT reimplement any of those
  rules -- the former Python judgement in
  ``src/intel/licenses.py`` was deleted when this contract landed;
  that module is now the adapter over this client (GitHub
  fetching, candidate/proposal assembly and persistence stay
  Python single truth; the public LICENSE text is the judgement
  input and crosses the IPC boundary, never user content).
- If no transport is available the caller must fail closed: the
  adapter raises and the intel scan fails loudly -- no allowed
  verdict is fabricated, no licence is guessed from a repository
  label, and no Python fallback decision path runs when the core
  is down.

Space: intel scanning is global, so calls travel under the
existing ``global_legacy`` bucket, mirroring knowledge
abstention. The signed envelope and params space must match, and
the TS core refuses a payload ``space_id`` /
``license_space_id`` that disagrees. The bucket grants nothing.

Transport is injected like the other cores: the persistent
sidecar host supplies IPC method ``license.assessment``; the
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
    "assess",
    "decide",
    "assess_and_decide",
    "unknown",
    "unknown_and_decide",
})

CORE_PATH = sidecar_core_path("license-assessment.ts")


class LicenseAssessmentContractError(CoreContractError):
    """Contract/transport failure. Fail closed on any of these."""


class LicenseAssessmentRefusalError(LicenseAssessmentContractError, CoreRefusalError):
    """The TS license assessment core refused; ``reason`` is readable."""


_SPEC = CoreContract(
    label="license assessment",
    ipc_method="license.assessment",
    ts_error_name="LicenseAssessmentError",
    methods=METHODS,
    contract_error=LicenseAssessmentContractError,
    refusal_error=LicenseAssessmentRefusalError,
    core_path=CORE_PATH,
    env_var="JARVIS_DUAL_ENGINE_LICENSE_ASSESSMENT_TS_CORE",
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


class LicenseAssessmentClient(CoreClient):
    """Typed-ish facade over the contract; every call is one dispatch."""

    SPEC = _SPEC


def sidecar_transport(sidecar: Any) -> Transport:
    """Adapt the single sidecar supervisor/client to the envelope
    (IPC ``license.assessment``); see contract.sidecar_transport."""
    return _sidecar_transport(_SPEC, sidecar)


def _supervisor_transport(request: dict[str, Any]) -> dict[str, Any]:
    return supervisor_transport(_SPEC, request)


_default_client: LicenseAssessmentClient | None = None


def default_client() -> LicenseAssessmentClient:
    """Default client on the one supervised sidecar; fail closed."""
    global _default_client
    if _default_client is None:
        _default_client = make_default_client(
            _SPEC, LicenseAssessmentClient, _supervisor_transport)
    return _default_client


def default_ts_core_path() -> Path:
    return _default_ts_core_path(_SPEC)


def oneshot_client() -> LicenseAssessmentClient:
    """Explicit one-shot test transport against the in-repo TS core."""
    return _oneshot_client(_SPEC, LicenseAssessmentClient)
