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


def _exact_text(value) -> Optional[str]:
    """Exact str without surrogates, or None.

    Subclasses are refused whole: overridden strip/encode/endswith
    hooks must never decide a name, identity or value, and surrogate
    text crashes utf-8 encoding downstream (filenames, AAD, JSON).
    """
    if type(value) is not str:
        return None
    if any(0xD800 <= ord(ch) <= 0xDFFF for ch in value):
        return None
    return value


def secret_name(value) -> Optional[str]:
    """A usable secret name, or None for garbage.

    Names are opaque ids: no control characters (they ride into file
    names, Vault paths and AAD), not blank, bounded, and never ending
    in the ownership-record suffix (key collision with the binding
    record in the same namespace).
    """
    value = _exact_text(value)
    if value is None:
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
    if type(value) is str and value.endswith(_OWNERSHIP_SUFFIX):
        raise ValueError("invalid secret name")


def secret_name_or_raise(value) -> str:
    name = secret_name(value)
    if name is None:
        raise ValueError("invalid secret name")
    return name


def secret_value(value, *, allow_empty: bool = False) -> Optional[str]:
    """A storable secret value (text only, bounded), or None."""
    value = _exact_text(value)
    if value is None or len(value) > _MAX_VALUE:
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
    value = _exact_text(value)
    if value is None or len(value) > _MAX_SPACE:
        return None
    if any(ch.isspace() or ord(ch) < 0x20 or ord(ch) == 0x7F
           for ch in value):
        return None
    return value


_MAX_PATH = 4096
_MAX_PASSPHRASE = 4096
_MIN_NEW_PASSPHRASE = 8


def secret_path(value) -> Optional[str]:
    """A usable filesystem path text, or None for garbage shapes."""
    # Only exact text or a real pathlib path: an evil __fspath__
    # must never redirect where secret material is read/written.
    from pathlib import Path, PosixPath, WindowsPath
    if type(value) in (Path, PosixPath, WindowsPath):
        value = str(value)
    value = _exact_text(value)
    if value is None or not value.strip() or len(value) > _MAX_PATH:
        return None
    if any(ord(ch) < 0x20 or ord(ch) == 0x7F for ch in value):
        return None
    return value


def secret_passphrase(value, *, new: bool = False) -> Optional[str]:
    """Passphrase text; new passphrases need a minimum length.

    Existing stores keep unlocking with their historical passphrase
    (``new=False`` only judges shape); creating/rotating to a trivial
    passphrase is refused.
    """
    if value is None:
        return None
    value = _exact_text(value)
    if value is None or not value or len(value) > _MAX_PASSPHRASE:
        return None
    if new and len(value) < _MIN_NEW_PASSPHRASE:
        return None
    return value


def secret_kdf(value) -> Optional[str]:
    # Exact text only: an evil __eq__ must never read as a known KDF.
    return value if type(value) is str and value in (
        "argon2", "pbkdf2") else None


_TRUE_FLAGS = frozenset({"1", "true", "yes", "on"})


def secret_env_flag(value) -> bool:
    """An explicit opt-in env flag; only true spellings enable.

    ``"false"``/``"0"``/``"off"``/garbage are truthy strings -- for
    the dev-ephemeral plaintext backend that misreading silently
    downgrades secret storage to memory, so anything but an exact
    true spelling reads disabled.
    """
    return type(value) is str and value.strip().lower() in _TRUE_FLAGS
