"""Company member-email policy checks (F-line Rakazo wiring).

Real call path for the Rakazo ports in ``src/integrations/rakazo/``:

* ``email_typo.suggest_email_correction`` -- advisory typo suggestion
  for a member/account email (``a@gmial.com`` -> ``a@gmail.com``).
* ``organization_domains.normalize_allowed_domain`` /
  ``email_matches_allowed_domains`` -- organization allowed-domain
  validation and whole-domain membership check.

Both ports default ON (explicit opt-out via their env flags) and are
called fail-open from here: a disabled or broken port degrades to
"no suggestion" / "match unknown" (``None``) and never raises into
the caller, so these checks can never block company/member flows.
A typo is a suggestion only -- the address as entered always stands.
A domain mismatch is reported, not enforced, by this layer.

Import fail-open (audit fix 2026-12-17): if a Rakazo port module
itself fails to import, this module still loads with inert fallbacks
(ports report disabled), so ``company_space_api`` and the member
flows never die at import time over an advisory check.
"""
from __future__ import annotations

import logging
from collections.abc import Sequence
from typing import Any

logger = logging.getLogger(__name__)

try:
    from ..integrations.rakazo.email_typo import (
        email_typo_enabled,
        suggest_email_correction,
    )
except Exception:  # noqa: BLE001 - advisory port; import fail-open
    logger.warning(
        "rakazo email_typo port unavailable; typo suggestions disabled",
        exc_info=True,
    )

    def email_typo_enabled() -> bool:  # type: ignore[no-redef]
        return False

    def suggest_email_correction(email: Any) -> None:  # type: ignore[no-redef]
        return None


try:
    from ..integrations.rakazo.organization_domains import (
        MAX_ORGANIZATION_ALLOWED_DOMAINS,
        email_matches_allowed_domains,
        normalize_allowed_domain,
        organization_domains_enabled,
    )
except Exception:  # noqa: BLE001 - advisory port; import fail-open
    logger.warning(
        "rakazo organization_domains port unavailable; "
        "allowed-domain checks report unchecked",
        exc_info=True,
    )
    # Mirror of the port cap so the response shape stays stable while
    # the port is unavailable (checked=False carries the real signal).
    MAX_ORGANIZATION_ALLOWED_DOMAINS = 20  # type: ignore[no-redef]

    def organization_domains_enabled() -> bool:  # type: ignore[no-redef]
        return False

    def normalize_allowed_domain(domain: Any) -> None:  # type: ignore[no-redef]
        return None

    def email_matches_allowed_domains(  # type: ignore[no-redef]
        email: Any, allowed_domains: Any
    ) -> None:
        return None

__all__ = ["check_member_email", "validate_allowed_domains"]


def validate_allowed_domains(domains: Sequence[Any]) -> dict[str, Any]:
    """Normalize an organization's allowed-domain list, advisory only.

    Returns the deduplicated normalized domains (order preserved),
    the raw entries that are not plain host names, and whether the
    list exceeds the per-organization cap. Never raises: when the
    port is disabled/broken every entry is reported unchecked
    (``checked=False``) instead of failing the caller.
    """
    raw = list(domains or [])
    result: dict[str, Any] = {
        "checked": False,
        "allowed_domains": [],
        "invalid_domains": [],
        "max_allowed_domains": MAX_ORGANIZATION_ALLOWED_DOMAINS,
        "exceeds_max": len(raw) > MAX_ORGANIZATION_ALLOWED_DOMAINS,
        "valid": False,
    }
    try:
        if not organization_domains_enabled():
            result["invalid_domains"] = [str(d) for d in raw]
            return result
        normalized: list[str] = []
        invalid: list[str] = []
        for entry in raw:
            domain = (
                normalize_allowed_domain(entry)
                if isinstance(entry, str)
                else None
            )
            if domain is None:
                invalid.append(str(entry))
            elif domain not in normalized:
                normalized.append(domain)
    except Exception:  # noqa: BLE001 - advisory port; fail open
        result["invalid_domains"] = [str(d) for d in raw]
        return result
    result.update(
        checked=True,
        allowed_domains=normalized,
        invalid_domains=invalid,
        exceeds_max=len(normalized) > MAX_ORGANIZATION_ALLOWED_DOMAINS,
        valid=not invalid
        and len(normalized) <= MAX_ORGANIZATION_ALLOWED_DOMAINS,
    )
    return result


def check_member_email(
    email: Any, allowed_domains: Sequence[Any] = ()
) -> dict[str, Any]:
    """Advisory check of a member email against typo + domain rules.

    ``suggestion`` is the likely intended address or ``None``;
    ``matches_allowed_domains`` is True/False, or ``None`` when the
    domain check could not run (port off/broken, or the supplied
    allowlist itself contains invalid entries -- an unusable
    allowlist must not silently pass or fail anyone). Never raises.
    """
    address = email.strip() if isinstance(email, str) else ""
    suggestion: str | None = None
    typo_checked = False
    try:
        if address and email_typo_enabled():
            suggestion = suggest_email_correction(address)
            typo_checked = True
    except Exception:  # noqa: BLE001 - suggestion only; fail open
        suggestion, typo_checked = None, False

    domains = validate_allowed_domains(allowed_domains)
    matches: bool | None = None
    if domains["checked"] and not domains["invalid_domains"]:
        try:
            matches = email_matches_allowed_domains(
                address, domains["allowed_domains"]
            )
        except Exception:  # noqa: BLE001 - advisory; unknown, not a block
            matches = None

    return {
        "email": address,
        "suggestion": suggestion,
        "email_typo_checked": typo_checked,
        "allowed_domains": domains["allowed_domains"],
        "invalid_domains": domains["invalid_domains"],
        "organization_domains_checked": domains["checked"],
        "matches_allowed_domains": matches,
    }
