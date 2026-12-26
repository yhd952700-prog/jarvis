"""Collaboration-role judgement (chief / lead / member).

Single authority for Bot identity role parsing.  Before this
module each surface compared raw strings: validate stripped
but did not casefold (``"Chief"`` rejected, and a stock row
with that spelling read back as the default member config),
``_is_chief_config`` bool()-ified ``is_chief`` so the string
``"false"`` granted the chief avatar to a member, and gateway
demotion / first-lead reads saw ``" Chief "`` as neither
chief nor lead.

Rules:
- Role words are strip + casefold normalized; the retired
  ``observer`` spelling reads as ``member`` (existing口径).
- Missing/blank reads the caller's default (``member`` for
  writes, ``None`` when unspecified must stay visible).
- Non-strings and unknown words are invalid (``None``),
  never str()-ified into a role.
- ``collaboration_role`` is the authority; ``is_chief`` is
  derived.  An explicit member/lead role wins over any
  ``is_chief`` flag.  Only a legacy config with no role at
  all may declare chief via a real boolean ``is_chief: true``
  (string/number flags never grant chief).
"""
from __future__ import annotations

from typing import Any, Optional

COLLABORATION_ROLES = ("chief", "lead", "member")
_RETIRED_ROLES = {"observer": "member"}


def parse_collaboration_role(
        value: Any, *, default: Optional[str] = "member",
) -> Optional[str]:
    """Normalized collaboration role, or None when invalid.

    ``None``/blank string reads ``default``; pass
    ``default=None`` to keep unspecified distinguishable
    from an explicit member.
    """
    if value is None:
        return default
    if not isinstance(value, str):
        return None
    word = value.strip().casefold()
    if not word:
        return default
    word = _RETIRED_ROLES.get(word, word)
    return word if word in COLLABORATION_ROLES else None


def _identity(config: Any) -> dict:
    if not isinstance(config, dict):
        return {}
    identity = config.get("identity")
    return identity if isinstance(identity, dict) else {}


def config_collaboration_role(config: Any) -> str:
    """Role declared by an advanced_config, ``""`` if none/invalid."""
    role = parse_collaboration_role(
        _identity(config).get("collaboration_role"), default=None)
    return role or ""


def is_chief_config(config: Any) -> bool:
    """Whether an advanced_config declares the chief (CEO).

    Explicit role wins; the derived ``is_chief`` flag only
    counts for legacy configs carrying no role, and only as
    a real boolean True.
    """
    identity = _identity(config)
    role = parse_collaboration_role(
        identity.get("collaboration_role"), default=None)
    if role is not None:
        return role == "chief"
    if identity.get("collaboration_role") not in (None, ""):
        return False  # explicit but invalid role: fail closed
    return identity.get("is_chief") is True


def bot_collaboration_role(bot: Any) -> str:
    """Role of a Bot row dict, ``""`` if none/invalid."""
    if not isinstance(bot, dict):
        return ""
    return config_collaboration_role(bot.get("advanced_config"))
