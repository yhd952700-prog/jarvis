"""Organization allowed-domain rules — adapter over the TS authority.

Provenance: Rakazo (elie222/rakazo) @
1cf4ae3349e602973d8212eb30edb941a26698b3,
packages/core/src/account/organization-domains.ts (its one imported
constant, MESSAGING_EMAIL_SUFFIX, from
packages/core/src/account/signup-policy.ts). Apache-2.0
(packages/core/package.json declares "license": "Apache-2.0",
covered by the repository root LICENSE/NOTICE; LICENSE.txt and
NOTICE.txt bundled in this package).

Dual-engine sixth batch (2026-12-19): the judgement (domain regex,
length caps, messaging-domain exclusion, whole-domain match rule)
was deleted from Python and now lives only in
``sidecar/src/account-email.ts``, reached via
``src/dual_engine/account_email.py`` (IPC ``account.email``). This
module keeps the former Python API shape and the rollback flag;
it contains no decision rules. Sidecar unavailable raises — the
caller reports the domain check as unknown, never a fabricated
match or mismatch.
"""

from __future__ import annotations

from src.common.env_parse import env_flag
from src.common.org_value import (
    org_domain_input,
    org_domain_list,
    org_domain_raw_input,
    org_email_input,
    org_matches,
    org_space_input,
)
from collections.abc import Sequence
from typing import Any

ENABLED_ENV = "JARVIS_RAKAZO_ORGANIZATION_DOMAINS_ENABLED"

# Contract mirror of the TS core's MAX_ORGANIZATION_ALLOWED_DOMAINS,
# kept only so the unchecked response shape stays stable while the
# core is unavailable; the checked verdict's cap always comes from
# the TS core, and tests pin the two values equal.
MAX_ORGANIZATION_ALLOWED_DOMAINS = 20


class RakazoOrganizationDomainsDisabled(RuntimeError):
    """Raised when the organization-domains core is used while flag is off."""


def organization_domains_enabled() -> bool:
    """Default ON since the F-line wiring batch (feature/rakazo-wire):
    the core is called from the company allowed-domain validate +
    member-email check endpoints, advisory only, so it is safe
    enabled. Opt out explicitly with
    JARVIS_RAKAZO_ORGANIZATION_DOMAINS_ENABLED=0 (or false/no/off)."""
    return env_flag(ENABLED_ENV)


def _require_enabled() -> None:
    if not organization_domains_enabled():
        raise RakazoOrganizationDomainsDisabled(
            f"Rakazo organization-domains core is disabled "
            f"(set {ENABLED_ENV}=1 to enable)"
        )


def _core(client: Any) -> Any:
    if client is not None:
        return client
    from src.dual_engine.account_email import default_client

    return default_client()


def normalize_allowed_domain(
    raw: str, space_id: str = "", *, client: Any = None
) -> str | None:
    """A domain as an organization stores it, or None for anything
    that is not a plain host name with a dot. Judgement is the TS
    core's; ``space_id`` is the caller's Space (empty = explicitly
    unbound, global_legacy envelope bucket)."""
    _require_enabled()
    judged = org_domain_raw_input(raw)
    if judged is None:
        return None
    space = org_space_input(space_id)
    from src.dual_engine.account_email import envelope_space_id

    result = _core(client).call(
        "normalize_allowed_domain",
        envelope_space_id(space),
        {"domain": judged, "space_id": space},
    )
    domain = result.get("domain") if isinstance(result, dict) else None
    # Core verdict must already be canonical; a trailing-dot or
    # upper-case echo is a compromised core, not a domain.
    return domain if org_domain_input(domain) == domain else None


def email_matches_allowed_domains(
    email: str,
    allowed_domains: Sequence[str],
    space_id: str = "",
    *,
    client: Any = None,
) -> bool:
    """Whether an address may join under an allowlist (whole-domain
    match only). Judgement is the TS core's."""
    _require_enabled()
    judged_email = org_email_input(email)
    judged_domains = org_domain_list(allowed_domains)
    if judged_email is None or judged_domains is None:
        return False
    space = org_space_input(space_id)
    from src.dual_engine.account_email import envelope_space_id

    result = _core(client).call(
        "email_matches_allowed_domains",
        envelope_space_id(space),
        {
            "email": judged_email,
            "allowed_domains": judged_domains,
            "space_id": space,
        },
    )
    return org_matches(result)
