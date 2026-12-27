"""Sole authority for secret-store name/value/space shape judging.

Garbage shapes fail closed: write surfaces raise a neutral ValueError,
read surfaces return None/False. Nothing here echoes the rejected
value back to the caller.
"""
from __future__ import annotations

from typing import Optional

_OWNERSHIP_SUFFIX = ".__ownership__"
_MAX_NAME = 512
_MAX_VALUE = 1_000_000
_MAX_SPACE = 200


def secret_name(value) -> Optional[str]:
    """A usable secret name, or None for garbage.

    Names are opaque ids: no control characters (they ride into file
    names, Vault paths and AAD), not blank, bounded, and never ending
    in the ownership-record suffix (key collision with the binding
    record in the same namespace).
    """
    if not isinstance(value, str):
        return None
    if not value.strip() or len(value) > _MAX_NAME:
        return None
    if value.endswith(_OWNERSHIP_SUFFIX):
        return None
    if any(ord(ch) < 0x20 or ord(ch) == 0x7F for ch in value):
        return None
    return value


def reject_ownership_suffix_name(value) -> None:
    """Raise for a name colliding with an ownership record key.

    Read/delete surfaces otherwise fail closed quietly for garbage
    names, but the ownership-suffix shape is a namespace-collision
    attempt against the binding record and must be refused loudly
    (vault-sweep2), never read as the binding or deleted as a value.
    """
    if isinstance(value, str) and value.endswith(_OWNERSHIP_SUFFIX):
        raise ValueError("invalid secret name")


def secret_name_or_raise(value) -> str:
    name = secret_name(value)
    if name is None:
        raise ValueError("invalid secret name")
    return name


def secret_value(value, *, allow_empty: bool = False) -> Optional[str]:
    """A storable secret value (text only, bounded), or None."""
    if not isinstance(value, str) or len(value) > _MAX_VALUE:
        return None
    if not value and not allow_empty:
        return None
    return value


def secret_value_or_raise(value) -> str:
    judged = secret_value(value)
    if judged is None:
        raise ValueError("invalid secret value")
    return judged


def secret_space_key(value) -> Optional[str]:
    """A Space identity token; "" means no Space context.

    Containers/bools/numbers are not identities -- ``str()`` of them
    must never match a stored binding.
    """
    if not isinstance(value, str) or len(value) > _MAX_SPACE:
        return None
    if any(ch.isspace() or ord(ch) < 0x20 or ord(ch) == 0x7F
           for ch in value):
        return None
    return value
