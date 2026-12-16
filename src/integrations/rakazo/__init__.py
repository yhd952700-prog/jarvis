"""Rakazo ports for Jarvis (F line).

First module: three-zone shell layout ratio resolver, design-ported
from elie222/rakazo (Apache-2.0). No upstream code was checked out,
copied, or executed; see THIRD_PARTY_NOTICES.md and SBOM-rakazo.json
in this package. Behind a feature flag that defaults OFF; not wired
into the workbench or Runtime.
"""

from .email_typo import (
    RakazoEmailTypoDisabled,
    email_typo_enabled,
    suggest_email_correction,
)
from .organization_domains import (
    MAX_ORGANIZATION_ALLOWED_DOMAINS,
    RakazoOrganizationDomainsDisabled,
    email_matches_allowed_domains,
    normalize_allowed_domain,
    organization_domains_enabled,
)
from .layout_ratios import (
    CHAT_MIN_WIDTH,
    MOBILE_BREAKPOINT,
    PANEL_DEFAULT_WIDTH,
    ROSTER_COLLAPSED_WIDTH,
    ROSTER_DEFAULT_WIDTH,
    ROSTER_MAX_WIDTH,
    ROSTER_MIN_WIDTH,
    LayoutResolution,
    RakazoLayoutDisabled,
    clamp_roster_width,
    layout_enabled,
    resolve_layout,
)

__all__ = [
    "CHAT_MIN_WIDTH",
    "RakazoEmailTypoDisabled",
    "email_typo_enabled",
    "suggest_email_correction",
    "MOBILE_BREAKPOINT",
    "PANEL_DEFAULT_WIDTH",
    "ROSTER_COLLAPSED_WIDTH",
    "ROSTER_DEFAULT_WIDTH",
    "ROSTER_MAX_WIDTH",
    "ROSTER_MIN_WIDTH",
    "LayoutResolution",
    "RakazoLayoutDisabled",
    "clamp_roster_width",
    "layout_enabled",
    "MAX_ORGANIZATION_ALLOWED_DOMAINS",
    "RakazoOrganizationDomainsDisabled",
    "email_matches_allowed_domains",
    "normalize_allowed_domain",
    "organization_domains_enabled",
    "resolve_layout",
]
