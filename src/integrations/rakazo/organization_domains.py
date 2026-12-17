"""Organization allowed-domain rules, code-level ported for Jarvis.

Provenance
----------
Upstream project : Rakazo (elie222/rakazo) @ 1cf4ae3
Upstream path    : packages/core/src/account/organization-domains.ts
                   (read as plain text via git show; not checked out,
                   not executed, not imported). Its one imported
                   constant, MESSAGING_EMAIL_SUFFIX, was read the same
                   way from packages/core/src/account/signup-policy.ts
                   line 20 ("@messaging.invalid").
Copyright header : none in the source file; covered by the repository
                   root LICENSE/NOTICE. packages/core/package.json
                   declares "license": "Apache-2.0". The root NOTICE
                   does not mention this file.
License          : Apache-2.0; full text bundled verbatim as
                   LICENSE.txt and upstream NOTICE as NOTICE.txt in
                   this package (see THIRD_PARTY_NOTICES.md).

Port type: code-level rewrite TypeScript -> Python. The domain regex,
length caps, messaging-domain exclusion, and whole-domain match rule
are carried over item by item from the source file; no TypeScript
source text is copied verbatim. Modified for Jarvis: feature flag (default ON since
feature/rakazo-wire; explicit opt-out) and Python naming/typing.

Wired (feature/rakazo-wire) into the company allowed-domain
validate + member-email check endpoints via
src/company_space/email_policy.py: advisory validation, fail-open,
never blocks the main flow.
"""

from __future__ import annotations

import os
import re
from collections.abc import Sequence

ENABLED_ENV = "JARVIS_RAKAZO_ORGANIZATION_DOMAINS_ENABLED"

# Email domains one organization may limit its new members to.
MAX_ORGANIZATION_ALLOWED_DOMAINS = 20

# Short enough that an address on it fits the invitation limit and is
# audited whole. (Upstream comment, retained.)
_MAX_DOMAIN_LENGTH = 200
_DOMAIN = re.compile(
    r"^[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?(?:\.[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?)+$"
)
_MESSAGING_EMAIL_SUFFIX = "@messaging.invalid"
_MESSAGING_DOMAIN = _MESSAGING_EMAIL_SUFFIX[1:]


class RakazoOrganizationDomainsDisabled(RuntimeError):
    """Raised when the organization-domains port is used while flag is off."""


def organization_domains_enabled() -> bool:
    """Default ON since the F-line wiring batch (feature/rakazo-wire):
    the port is called from the company member-email / allowed-domain
    check endpoints, advisory and fail-open, so it is safe enabled.
    Opt out explicitly with JARVIS_RAKAZO_ORGANIZATION_DOMAINS_ENABLED=0 (or false/no/off)."""
    return (os.environ.get(ENABLED_ENV) or "").strip().lower() not in {
        "0",
        "false",
        "no",
        "off",
    }


def _require_enabled() -> None:
    if not organization_domains_enabled():
        raise RakazoOrganizationDomainsDisabled(
            f"Rakazo organization-domains port is disabled "
            f"(set {ENABLED_ENV}=1 to enable)"
        )


def normalize_allowed_domain(raw: str) -> str | None:
    """A domain as an organization stores it: lowercase, with at most
    one leading "@" dropped, or None for anything that is not a plain
    host name with a dot, such as a wildcard, a URL or a path.
    (Upstream doc comment, retained.)"""
    _require_enabled()
    trimmed = raw.strip().lower()
    domain = trimmed[1:] if trimmed.startswith("@") else trimmed
    if not domain or len(domain) > _MAX_DOMAIN_LENGTH or domain == _MESSAGING_DOMAIN:
        return None
    return domain if _DOMAIN.match(domain) else None


def email_matches_allowed_domains(email: str, allowed_domains: Sequence[str]) -> bool:
    """Whether an address may join under an allowlist: any address when
    the list is empty, else only one whose whole domain is listed, so a
    subdomain or a look-alike suffix never matches.
    (Upstream doc comment, retained.)"""
    _require_enabled()
    if len(allowed_domains) == 0:
        return True
    parts = email.strip().lower().split("@")
    if len(parts) != 2 or not parts[0] or not parts[1]:
        return False
    return parts[1] in allowed_domains
