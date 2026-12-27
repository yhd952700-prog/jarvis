"""Email-domain typo suggestion — adapter over the TS sole authority.

Provenance: Rakazo (elie222/rakazo) @
1cf4ae3349e602973d8212eb30edb941a26698b3,
packages/core/src/account/email-typo.ts. Apache-2.0
(packages/core/package.json declares "license": "Apache-2.0",
covered by the repository root LICENSE/NOTICE; LICENSE.txt and
NOTICE.txt bundled in this package).

Dual-engine sixth batch (2026-12-19): the judgement (known-domain
list, .com-typo set, optimal-string-alignment edit distance, guard
rules) was deleted from Python and now lives only in
``sidecar/src/account-email.ts``, reached via
``src/dual_engine/account_email.py`` (IPC ``account.email``). This
module keeps the former Python API shape and the rollback flag;
it contains no decision rules. Sidecar unavailable raises — the
caller reports the suggestion check as unknown, never a fabricated
suggestion or a silent "no typo".
"""

from __future__ import annotations

from src.common.env_parse import env_flag
from typing import Any

ENABLED_ENV = "JARVIS_RAKAZO_EMAIL_TYPO_ENABLED"


class RakazoEmailTypoDisabled(RuntimeError):
    """Raised when the Rakazo email-typo core is used while flag is off."""


def email_typo_enabled() -> bool:
    """Default ON since the F-line wiring batch (feature/rakazo-wire):
    the core is called from the company member-email check endpoint,
    advisory only, so it is safe enabled. Opt out explicitly with
    JARVIS_RAKAZO_EMAIL_TYPO_ENABLED=0 (or false/no/off)."""
    return env_flag(ENABLED_ENV)


def _require_enabled() -> None:
    if not email_typo_enabled():
        raise RakazoEmailTypoDisabled(
            f"Rakazo email-typo core is disabled (set {ENABLED_ENV}=1 to enable)"
        )


def suggest_email_correction(
    email: str, space_id: str = "", *, client: Any = None
) -> str | None:
    """A likely intended address when the domain looks mistyped.

    Example: ``a@gmial.com`` -> ``a@gmail.com``; ``None`` when no
    correction is suggested. Judgement is the TS core's; ``space_id``
    is the caller's Space (empty = explicitly unbound, travels under
    the global_legacy envelope bucket).
    """
    _require_enabled()
    from src.common.mail_value import (
        mail_address_or_empty, mail_suggestion_or_none)
    from src.common.policy_value import judged_policy_space

    if type(email) is not str:
        raise ValueError("email must be a string")
    address = mail_address_or_empty(email)
    if not address:
        return None
    from src.dual_engine.account_email import default_client, envelope_space_id

    core = client or default_client()
    clean_space = judged_policy_space(space_id) or ""
    result = core.call(
        "suggest_correction",
        envelope_space_id(clean_space),
        {"email": address, "space_id": clean_space},
    )
    suggestion = result.get("suggestion") \
        if isinstance(result, dict) else None
    return mail_suggestion_or_none(suggestion)
