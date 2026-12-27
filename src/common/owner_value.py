"""Owner / human-principal judgement sole authority (owner-check
2026-12-26, docs/OWNER-CHECK-20261226.md).

Who counts as the human owner, who may decide an approval, what a
valid owner principal / approvers list / channel sender id is --
previously each surface kept its own copy: two approval modules
duplicated the human-principal set, approvers stored as a bare
string matched by substring, create_company accepted an empty or
reserved ``role:`` creator, and channel sender ids were str()-ified
so stock ``None`` became whitelist member ``"None"``.
"""
from __future__ import annotations

import re
from typing import Any, FrozenSet, Optional

from .principal_names import (  # noqa: F401
    MAX_PRINCIPAL_CHARS, normalize_principal, principal_or_none)

#: Human principal names: the owner deciding a same-named bot's
#: request is not self-approval (approver comes from the viewer
#: principal, not a bot's self-claim).
HUMAN_PRINCIPALS = frozenset({"human", "hughes", "owner"})

_TELEGRAM_SENDER_RE = re.compile(r"[A-Za-z0-9_@.\-]{1,64}")
_WHATSAPP_DIGITS_RE = re.compile(r"\+?(\d{7,15})")


def owner_principal_or_none(value: Any) -> Optional[str]:
    """Canonical owner principal, or None when invalid.

    Same judgement as every principal write surface
    (:func:`principal_or_none`); kept as the owner-named entry so
    owner surfaces do not each re-derive it.
    """
    return principal_or_none(value)


def is_human_principal(value: Any) -> bool:
    """True iff ``value`` names the human owner principal."""
    if not isinstance(value, str):
        return False
    return normalize_principal(value).casefold() in HUMAN_PRINCIPALS


def decider_allowed(requester: Any, approver: Any) -> bool:
    """No self-approval: empty/non-string approver never decides;
    approver equal to requester (normalized, case-insensitive)
    never decides unless that name is the human owner principal.
    """
    # principal-check-b: garbage approver (role: reserved name,
    # newline/bidi, overlong) never decides -- same strict judgement
    # as every principal write surface, not normalize-only.
    canonical = principal_or_none(approver)
    if canonical is None:
        return False
    decider = canonical.casefold()
    if isinstance(requester, str):
        owner = normalize_principal(requester).casefold()
        if decider == owner and decider not in HUMAN_PRINCIPALS:
            return False
    return True


def approvers_or_none(value: Any) -> Optional[FrozenSet[str]]:
    """Approvers list judgement.

    ``None``/empty list -> empty set (caller may fall back to the
    owner).  A list/tuple/set of valid principals -> canonical set.
    Anything else (bare string, dict, invalid entry) -> None:
    invalid shape fails closed and must never read as "no approvers
    named" (which would fall back to owner decide) nor match by
    substring.
    """
    if value is None:
        return frozenset()
    if not isinstance(value, (list, tuple, set, frozenset)):
        return None
    out = set()
    for item in value:
        canonical = owner_principal_or_none(item)
        if canonical is None:
            return None
        out.add(canonical)
    return frozenset(out)


def channel_sender_or_none(channel: Any, value: Any) -> Optional[str]:
    """Channel sender id judgement (whitelist owner identity).

    Telegram: int chat id (never bool/float) or single-token string.
    WhatsApp: phone in any common spelling canonicalizes to
    ``whatsapp:+<digits>`` (the Twilio From shape), so the env owner
    binding, whitelist adds and inbound senders compare equal.
    Other channels have no wired owner identity -> None.
    """
    key = channel.strip().lower() if isinstance(channel, str) else ""
    if key == "telegram":
        if isinstance(value, bool):
            return None
        if isinstance(value, int):
            return str(value)
        if isinstance(value, str):
            text = value.strip()
            if _TELEGRAM_SENDER_RE.fullmatch(text):
                return text
        return None
    if key == "whatsapp":
        if not isinstance(value, str):
            return None
        text = value.strip().lower()
        if text.startswith("whatsapp:"):
            text = text[len("whatsapp:"):].strip()
        digits = re.sub(r"[\s\-()]", "", text)
        match = _WHATSAPP_DIGITS_RE.fullmatch(digits)
        if match is None:
            return None
        return "whatsapp:+" + match.group(1)
    return None


def owner_flag(value: Any) -> bool:
    """Owner authority flag: only the true JSON/Python bool grants.

    ``owner="false"`` / ``1`` / ``"yes"`` previously read truthy and
    cleared the emergency stop / resumed pauses / granted tools
    (owner-check-b 2026-12-26)."""
    return value is True


def owner_actor_or_empty(value: Any, *, max_len: int = 200) -> str:
    """Bounded single-line actor/reason text; garbage reads empty,
    never a repr riding into audit/state."""
    if not isinstance(value, str):
        return ""
    text = " ".join(value.split())
    return text[:max_len]


def stored_flag(value: Any, *, garbage: bool = False) -> bool:
    """Stored boolean judgement: canonical True/1 and False/0/None
    read as themselves; anything else (``"false"`` text included)
    reads ``garbage`` -- callers pick fail-closed per surface."""
    if value is True or (type(value) is int and value == 1):
        return True
    if value is False or value is None or (type(value) is int and value == 0):
        return False
    return garbage
