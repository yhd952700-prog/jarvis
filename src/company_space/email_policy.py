"""Company member-email policy checks — adapter over the TS core.

Real call path for the Rakazo account core
(``sidecar/src/account-email.ts``, IPC ``account.email`` via
``src/dual_engine/account_email.py``):

* email-domain typo suggestion (``a@gmial.com`` -> ``a@gmail.com``),
* organization allowed-domain validation + whole-domain match,
* the member-email / allowed-domain check aggregation.

Dual-engine sixth batch (2026-12-19): all judgement above was
deleted from Python (formerly ``src/integrations/rakazo/
email_typo.py``, ``organization_domains.py`` and this module's
aggregation) and lives only in the TS core. This module keeps the
rollback flags, the Space envelope, and the honest-unknown shape:
when a flag is off or the core is unavailable the check reports
``checked=False`` / ``matches=None`` / ``suggestion=None`` — never
a fabricated verdict, and never raises into the caller, so these
advisory checks can never block company/member flows. A typo is a
suggestion only; a domain mismatch is reported, not enforced.

Import fail-open (audit fix 2026-12-17): if a Rakazo adapter module
itself fails to import, this module still loads with inert
fallbacks (checks report unchecked), so ``company_space_api`` and
the member flows never die at import time over an advisory check.
"""
from __future__ import annotations

import logging
from collections.abc import Sequence
from typing import Any

logger = logging.getLogger(__name__)

try:
    from ..integrations.rakazo.email_typo import email_typo_enabled
except Exception:  # noqa: BLE001 - advisory port; import fail-open
    logger.warning(
        "rakazo email_typo adapter unavailable; typo suggestions disabled",
        exc_info=True,
    )

    def email_typo_enabled() -> bool:  # type: ignore[no-redef]
        return False


try:
    from ..integrations.rakazo.organization_domains import (
        MAX_ORGANIZATION_ALLOWED_DOMAINS,
        organization_domains_enabled,
    )
except Exception:  # noqa: BLE001 - advisory port; import fail-open
    logger.warning(
        "rakazo organization_domains adapter unavailable; "
        "allowed-domain checks report unchecked",
        exc_info=True,
    )
    # Contract mirror of the TS core cap so the unchecked response
    # shape stays stable while the core is unavailable
    # (checked=False carries the real signal).
    MAX_ORGANIZATION_ALLOWED_DOMAINS = 20  # type: ignore[no-redef]

    def organization_domains_enabled() -> bool:  # type: ignore[no-redef]
        return False

__all__ = ["check_member_email", "validate_allowed_domains"]


def _core_client() -> Any:
    """The one supervised sidecar client for the account email core."""
    from src.dual_engine.account_email import default_client

    return default_client()


def _call(method: str, space_id: str, params: dict[str, Any]) -> dict[str, Any]:
    from src.dual_engine.account_email import envelope_space_id

    from src.common.policy_value import judged_policy_space
    clean_space = judged_policy_space(space_id) or ""
    result = _core_client().call(
        method,
        envelope_space_id(clean_space),
        {**params, "space_id": clean_space},
    )
    if not isinstance(result, dict):
        raise RuntimeError("account email core returned a non-object verdict")
    return result


def validate_allowed_domains(
    domains: Sequence[Any], space_id: str = ""
) -> dict[str, Any]:
    """Normalize an organization's allowed-domain list, advisory only.

    Returns the deduplicated normalized domains (order preserved),
    the raw entries that are not plain host names, and whether the
    list exceeds the per-organization cap — all judged by the TS
    core. Never raises: when the flag is off or the core is
    unavailable every entry is reported unchecked
    (``checked=False``) instead of failing the caller.
    """
    from src.common.mail_value import (
        judged_validate_domains_verdict, mail_domain_entries)

    # A bare string is one domain, never its characters; exact
    # bounded entries only, garbage never echoes.
    raw = mail_domain_entries(domains)
    unchecked: dict[str, Any] = {
        "checked": False,
        "allowed_domains": [],
        "invalid_domains": list(raw),
        "max_allowed_domains": MAX_ORGANIZATION_ALLOWED_DOMAINS,
        "exceeds_max": len(raw) > MAX_ORGANIZATION_ALLOWED_DOMAINS,
        "valid": False,
    }
    if not organization_domains_enabled():
        return unchecked
    try:
        verdict = judged_validate_domains_verdict(
            _call("validate_allowed_domains", space_id,
                  {"domains": raw}),
            MAX_ORGANIZATION_ALLOWED_DOMAINS)
        if verdict is None:
            return unchecked
        return verdict
    except Exception:  # noqa: BLE001 - advisory; honest unknown
        logger.warning(
            "account email core unavailable; domains unchecked",
            exc_info=True,
        )
        return unchecked


def check_member_email(
    email: Any,
    allowed_domains: Sequence[Any] = (),
    space_id: str = "",
) -> dict[str, Any]:
    """Advisory check of a member email against typo + domain rules.

    ``suggestion`` is the likely intended address or ``None``;
    ``matches_allowed_domains`` is True/False, or ``None`` when the
    domain check could not run (flag off/core unavailable, or the
    supplied allowlist itself contains invalid entries — an
    unusable allowlist must not silently pass or fail anyone).
    The verdict is judged by the TS core in one dispatch; the
    rollback flags only say which halves are enabled. Never raises.
    """
    from src.common.mail_value import (
        judged_check_member_verdict, mail_address_or_empty,
        mail_domain_entries)

    address = mail_address_or_empty(email)
    raw_domains = mail_domain_entries(allowed_domains)
    unchecked = {
        "email": address,
        "suggestion": None,
        "email_typo_checked": False,
        "allowed_domains": [],
        "invalid_domains": list(raw_domains),
        "organization_domains_checked": False,
        "matches_allowed_domains": None,
    }
    try:
        verdict = judged_check_member_verdict(_call(
            "check_member_email",
            space_id,
            {
                "email": address,
                "allowed_domains": raw_domains,
                "include_suggestion": email_typo_enabled(),
                "include_domains": organization_domains_enabled(),
            },
        ), address)
        return verdict if verdict is not None else unchecked
    except Exception:  # noqa: BLE001 - advisory; honest unknown
        logger.warning(
            "account email core unavailable; member email unchecked",
            exc_info=True,
        )
        return unchecked
