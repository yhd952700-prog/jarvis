"""Validation shape judgement sole authority (validation-check 20261226).

Text-sanitize and host-command validation previously trusted caller
shapes: ``enabled="false"`` read truthy and bypassed the disable
switch, ``None`` text silently returned ``None``, path-qualified
``del.exe``/``/bin/rm`` escaped big-action classification, and
Windows protected-file variants (``master.key.`` trailing dot,
``master.key:ads`` alternate data stream, ``master.*`` wildcard)
passed validation inside allowed roots. All such judgement lives
here; callers delegate.
"""
from __future__ import annotations

import fnmatch
import re
from typing import Any, Iterable

__all__ = [
    "dangerous_flag",
    "judged_enabled",
    "judged_text",
    "program_basename",
    "protected_basename_hit",
]

_PROGRAM_SUFFIXES = (".exe", ".com", ".bat", ".cmd", ".ps1", ".msi")
_COMBINED_RF = re.compile(
    r"^-[a-z]*r[a-z]*f[a-z]*$|^-[a-z]*f[a-z]*r[a-z]*$", re.IGNORECASE
)
_DANGEROUS_LONG = frozenset({
    "--force", "--recursive", "--recurse", "-recurse", "-force",
})


def judged_text(value: Any) -> str:
    """Only real text; garbage raises TypeError, never rides through."""
    if not isinstance(value, str):
        raise TypeError(f"text must be str, got {type(value).__name__}")
    return value


def judged_enabled(value: Any, default: bool) -> bool:
    """Only True/False/None; ``"false"`` must not read truthy."""
    if value is None:
        return default
    if value is True or value is False:
        return value
    raise TypeError(f"enabled must be bool or None, got {type(value).__name__}")


def program_basename(token: Any) -> str:
    """Bare program name: strip quotes/path/suffix, lowercased."""
    if not isinstance(token, str):
        return ""
    text = token.strip().strip("\"'")
    text = re.split(r"[\\/]", text)[-1].lower()
    for suffix in _PROGRAM_SUFFIXES:
        if text.endswith(suffix) and suffix != ".msi":
            return text[: -len(suffix)]
    return text


def protected_basename_hit(basename: str, protected: Iterable[str]) -> bool:
    """Windows-aware protected-name match.

    Trailing dots/spaces and ``:stream`` ADS suffixes name the same
    file on Windows; wildcard basenames that could expand onto a
    protected name count as a hit (deny, not mere approval).
    """
    if not isinstance(basename, str):
        return False
    name = basename.strip().strip("\"'").lower()
    name = name.split(":", 1)[0].rstrip(". ")
    names = {str(p).lower() for p in protected}
    if name in names:
        return True
    if "*" in name or "?" in name:
        return any(fnmatch.fnmatchcase(p, name) for p in names)
    return False


def dangerous_flag(token: Any, dangerous: Iterable[str]) -> bool:
    """Dangerous switch judgement incl. ``--force=true`` long forms."""
    if not isinstance(token, str):
        return False
    head = token.strip().strip("\"'").lower().split("=", 1)[0]
    if head in {str(d).lower() for d in dangerous}:
        return True
    if head in _DANGEROUS_LONG:
        return True
    return bool(_COMBINED_RF.match(head))
