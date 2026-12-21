"""Python calling contract for the dual-engine account email core.

Single-authority split (Hughes dual-engine ruling, 2026-12-19):
- Account email judgement (email-domain typo suggestion,
  allowed-domain normalization, whole-domain allowlist matching,
  and the member-email / allowed-domain check aggregation) lives
  ONLY in the TypeScript core ``sidecar/src/account-email.ts``,
  ported from Rakazo (Apache-2.0, commit
  1cf4ae3349e602973d8212eb30edb941a26698b3,
  packages/core/src/account/email-typo.ts +
  organization-domains.ts + signup-policy.ts
  MESSAGING_EMAIL_SUFFIX). This module deliberately does NOT
  reimplement any of those rules — the former Python judgement in
  ``src/integrations/rakazo/email_typo.py``,
  ``organization_domains.py`` and
  ``src/company_space/email_policy.py`` was deleted when this
  contract landed; those modules are now adapter/shapes over this
  client.
- Python owns company/Space membership and persistence; it passes
  an email + allowlist snapshot in and reports the verdict. The
  check is advisory: a typo is a suggestion and a domain mismatch
  is reported, never enforced here.
- If no transport is available the caller must fail closed in the
  honest-unknown sense: ``checked=False`` / ``matches=None``, with
  no Python fallback decision path and no fabricated verdict (in
  particular never a silent match) when the core is down.

Space: company endpoints pass the company's real ``space_id``; an
explicitly unbound service call (``space_id`` "") uses the existing
``global_legacy`` bucket (src/ai/runtime_scope.py GLOBAL_SPACE) as
its envelope, mirroring budget/routines. The signed envelope and
params space must match, and the TS core refuses a payload space
that disagrees with the envelope.

Transport is injected like the other cores: the persistent sidecar
host supplies IPC method ``account.email``; the default client is
supervisor-backed (the one supervised sidecar, shared with the
computer/security/budget cores). ``node_oneshot_transport`` remains
an explicit test transport only."""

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
        "suggest_correction",
        "normalize_allowed_domain",
        "email_matches_allowed_domains",
        "validate_allowed_domains",
        "check_member_email",
    }
)

CORE_PATH = sidecar_core_path("account-email.ts")


class AccountEmailContractError(CoreContractError):
    """Contract/transport failure. Fail closed on any of these."""


class AccountEmailRefusalError(AccountEmailContractError, CoreRefusalError):
    """The TS account email core refused; ``reason`` is machine-readable."""


_SPEC = CoreContract(
    label="account email",
    ipc_method="account.email",
    ts_error_name="AccountEmailError",
    methods=METHODS,
    contract_error=AccountEmailContractError,
    refusal_error=AccountEmailRefusalError,
    core_path=CORE_PATH,
    env_var="JARVIS_DUAL_ENGINE_ACCOUNT_EMAIL_TS_CORE",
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


class AccountEmailClient(CoreClient):
    """Typed-ish facade over the contract; every call is one dispatch."""

    SPEC = _SPEC


def sidecar_transport(sidecar: Any) -> Transport:
    """Adapt the single sidecar supervisor/client to the envelope
    (IPC ``account.email``); see contract.sidecar_transport."""
    return _sidecar_transport(_SPEC, sidecar)


def _supervisor_transport(request: dict[str, Any]) -> dict[str, Any]:
    return supervisor_transport(_SPEC, request)


_default_client: AccountEmailClient | None = None


def default_client() -> AccountEmailClient:
    """Default client on the one supervised sidecar; fail closed."""
    global _default_client
    if _default_client is None:
        _default_client = make_default_client(
            _SPEC, AccountEmailClient, _supervisor_transport)
    return _default_client


def default_ts_core_path() -> Path:
    return _default_ts_core_path(_SPEC)


def oneshot_client() -> AccountEmailClient:
    """Explicit one-shot test transport against the in-repo TS core."""
    return _oneshot_client(_SPEC, AccountEmailClient)
