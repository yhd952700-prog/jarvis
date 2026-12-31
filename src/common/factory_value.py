"""Factory construction-shape judgement (factory-check).

Kernel/plugin/upgrade/storage factories accepted garbage shapes raw:
container scopes rode bundles, a garbage mechanism crashed compress,
evil str subclasses ran hooks, upgrade timeouts were never judged.
Exact types only; hooks never run; garbage reads None for callers to
refuse neutrally. Scope vocabulary delegates to executor_value.
"""
from __future__ import annotations
from src.common.policy_value import finite_number_or_none
from .enum_value import canonical_enum_or_none

import re
from enum import Enum
from pathlib import Path, PosixPath, WindowsPath
from typing import Any, Iterable, Optional, Type

from src.common.executor_value import SCOPES

__all__ = [
    "correlation_id_or_none", "enum_or_none", "factory_token_or_none",
    "kernel_scope_or_none", "path_or_none", "sha256_or_none",
    "timeout_seconds_or_none",
]

_HEX64 = re.compile(r"^[0-9a-f]{64}$")


def kernel_scope_or_none(value: Any) -> Optional[str]:
    """L0-L7 exact string (or enum carrying one) or None."""
    return canonical_enum_or_none(value, SCOPES)


def enum_or_none(value: Any, enum_cls: Type[Enum]) -> Optional[Enum]:
    """Exact enum member, or exact value token naming one, or None."""
    if type(value) is enum_cls:
        return value
    if type(value) is str:
        for member in enum_cls:
            if member.value == value:
                return member
    return None


def correlation_id_or_none(value: Any) -> Optional[str]:
    if type(value) is str and 0 < len(value) <= 128 and all(
            ord(c) >= 32 and ord(c) != 127 for c in value):
        return value
    return None


def factory_token_or_none(value: Any,
                          allowed: Iterable[str]) -> Optional[str]:
    if type(value) is not str:
        return None
    # Bounded scan (ci-check-cluster-a28): frozenset(allowed)
    # materialised an unbounded/infinite iterable whole and an
    # evil __iter__ crashed out of the garbage-None contract; a
    # bare string matched per character. Scan at most 10000
    # exact-string candidates; a bare string is one candidate.
    from itertools import islice

    if type(allowed) is str:
        allowed = [allowed]
    try:
        for candidate in islice(allowed, 10000):
            if type(candidate) is str and candidate == value:
                return value
    except Exception:
        return None
    return None


def timeout_seconds_or_none(value: Any) -> Optional[float]:
    """Exact finite seconds in (0, 300]; bool/str/negative is garbage."""
    number = finite_number_or_none(value)
    if number is not None and 0 < number <= 300:
        return number
    return None


def sha256_or_none(value: Any) -> Optional[str]:
    """Absent reads None sentinel via caller; here exact hex64 or None.

    Returns the normalised digest, or None for garbage/absent alike --
    callers that must distinguish check ``value is not None`` first.
    """
    if type(value) is str:
        digest = value.strip().lower()
        if _HEX64.match(digest):
            return digest
    return None


def path_or_none(value: Any) -> Optional[Path]:
    """Exact str/Path, bounded, no control characters, or None.

    Concrete PosixPath/WindowsPath only: ``type is Path`` never
    matches a real Path (Path() constructs the concrete subclass),
    which rejected every legitimate Path caller (upgrade
    release_dir); user subclasses with evil hooks stay refused.
    """
    if type(value) in (Path, PosixPath, WindowsPath):
        text = str(value)
    elif type(value) is str:
        text = value
    else:
        return None
    if not text or len(text) > 4096 or any(
            ord(c) < 32 or ord(c) == 127 for c in text):
        return None
    return Path(text)
