"""Grant shape judgement (grant check 2026-12-26).

Single authority for the grant faces not owned elsewhere:
connect-apps L2 Space / L3 tool grants and visible-bot lists,
RBAC role grants, and GDPR consent grants.  Capability /
sovereignty / export grants stay with ``capability_value``,
permission-centre grants with ``permission_value``, host-command
grants with ``shell_value`` -- this module delegates token / enum /
flag judgement to ``capability_value``.

Before this, each face read its own inputs loosely:
``enabled="false"`` enabled a Space grant, a bare-string
visible-bot list ``"alice"`` granted wildcard tool access to the
single-character agents a/l/i/c/e, ``is_root="false"`` bypassed
the account-owner check, stored garbage grant rows (``enabled``
text ``"false"``, bogus access/policy) authorized reads, RBAC
role grants crashed after half-applying, a bare-string role set
substring-matched the required role, and a bare-string consent
scope substring-matched narrower scopes.  Write faces refuse
(None / caller raises); read faces clean garbage to
disabled/denied and never match a real grant.
"""
from __future__ import annotations

import math
from typing import Any, List, Optional, Tuple

from .capability_value import (
    enum_value_or_none, single_line_or_none, text_or_none, true_flag)

MAX_GRANT_ID_CHARS = 256
MAX_GRANT_ITEMS = 1000
MAX_CONSENT_SECONDS = 100 * 365 * 24 * 3600

__all__ = [
    "MAX_CONSENT_SECONDS", "MAX_GRANT_ITEMS", "actor_or_none",
    "consent_scope_or_none", "enum_or_none", "expires_seconds_or_none",
    "grant_id_or_none", "grant_ids_or_none", "stored_enabled",
    "text_or_none", "true_flag",
]


def grant_id_or_none(value: Any) -> Optional[str]:
    """Bounded single-line grant identity (stripped), or None."""
    return single_line_or_none(value, MAX_GRANT_ID_CHARS)


def actor_or_none(value: Any) -> Optional[str]:
    """Grant actor: empty allowed, garbage refused (never repr)."""
    if value is None or value == "":
        return ""
    return single_line_or_none(value, MAX_GRANT_ID_CHARS)


def grant_ids_or_none(value: Any) -> Optional[List[str]]:
    """Granted identities: bare string is ONE id, garbage None.

    ``None`` reads as the empty list (no visible bots); duplicates
    collapse, order is sorted for a stable stored form.
    """
    if value is None:
        return []
    if isinstance(value, str):
        value = [value]
    if isinstance(value, (set, frozenset)):
        value = list(value)
    if not isinstance(value, (list, tuple)) \
            or len(value) > MAX_GRANT_ITEMS:
        return None
    judged = []
    for item in value:
        ident = grant_id_or_none(item)
        if ident is None:
            return None
        judged.append(ident)
    return sorted(set(judged))


def consent_scope_or_none(value: Any) -> Optional[List[str]]:
    """Consent scope names: bare string is ONE scope, garbage None."""
    if value is None:
        return []
    return grant_ids_or_none(value)


def enum_or_none(value: Any,
                 allowed: Tuple[str, ...]) -> Optional[str]:
    return enum_value_or_none(value, allowed)


def stored_enabled(value: Any) -> bool:
    """Stored grant flag: only canonical 1/True is enabled.

    Legacy text ``"false"`` / ``2`` / garbage read disabled --
    ``bool("false")`` must never resurrect a revoked grant.
    """
    return value is True or (type(value) is int and value == 1)


def expires_seconds_or_none(value: Any) -> Optional[float]:
    """Consent lifetime seconds: finite number in (0, max], else None.

    ``None`` (no expiry) is handled by the caller; bool/string/
    negative/NaN lifetimes are garbage, never a silent no-expiry.
    """
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    number = float(value)
    if not math.isfinite(number) or number <= 0 \
            or number > MAX_CONSENT_SECONDS:
        return None
    return number
