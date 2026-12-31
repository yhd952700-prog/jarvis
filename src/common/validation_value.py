"""Validation shape judgement sole authority (validation-check 20261226; b 20261228 residual shadow/evil).

Text-sanitize and host-command validation previously trusted caller
shapes: ``enabled="false"`` read truthy and bypassed the disable
switch, ``None`` text silently returned ``None``, path-qualified
``del.exe``/``/bin/rm`` escaped big-action classification, and
Windows protected-file variants (``master.key.`` trailing dot,
``master.key:ads`` alternate data stream, ``master.*`` wildcard)
passed validation inside allowed roots. All such judgement lives
here; callers delegate.

glob-check-d: character-class wildcard basenames (``[m]aster.key``)
bypassed protected judgement (only ``*``/``?`` counted), fullwidth /
homoglyph / invisible / NFD shadow spellings read clean, evil
str/list hooks crashed, and bare-string/None/unbounded protected
containers read clean.  Exact bounded shapes only; shadow
spellings canonicalise to one identity or read hit (fail closed).
"""
from __future__ import annotations

from src.common.policy_value import UNSAFE_TEXT_CATEGORIES

import fnmatch
import re
import unicodedata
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
    if type(value) is not str:
        raise TypeError(f"text must be str, got {type(value).__name__}")
    return value


def judged_enabled(value: Any, default: bool) -> bool:
    """Only True/False/None; ``"false"`` must not read truthy."""
    if type(default) is not bool:
        raise TypeError(f"default must be bool, got {type(default).__name__}")
    if value is None:
        return default
    if value is True or value is False:
        return value
    raise TypeError(f"enabled must be bool or None, got {type(value).__name__}")


_MAX_NAMES = 1024
_MAX_NAME_CHARS = 1024


def _canonical(text: str) -> str:
    folded = unicodedata.normalize("NFKC", text)
    folded = "".join(
        " " if unicodedata.category(ch) == "Zs" else ch for ch in folded)
    return folded.casefold()


def _shadow(text: str) -> bool:
    from .path_value import filler_or_noncharacter, mixed_homoglyph

    return (filler_or_noncharacter(text) or mixed_homoglyph(text)
            or any(unicodedata.category(ch) in UNSAFE_TEXT_CATEGORIES
                   for ch in text))


def _judged_names(values: Any):
    """Exact bounded container of exact bounded names, else None."""
    if type(values) not in (list, tuple, set, frozenset) \
            or len(values) > _MAX_NAMES:
        return None
    names = set()
    for value in values:
        if type(value) is not str or len(value) > _MAX_NAME_CHARS \
                or _shadow(value):
            return None
        names.add(_canonical(value.strip().strip("\"'")))
    return names


def program_basename(token: Any) -> str:
    """Bare program name: strip quotes/path/suffix, lowercased."""
    if type(token) is not str:
        return ""
    from .principal_names import shadow_fold_text

    text = shadow_fold_text(token.strip().strip("\"'"))
    text = re.split(r"[\\/]", text)[-1]
    text = _canonical(text).split(":", 1)[0].rstrip(". ")
    for suffix in _PROGRAM_SUFFIXES:
        if text.endswith(suffix) and suffix != ".msi":
            return text[: -len(suffix)]
    return text


def protected_basename_hit(basename: str, protected: Iterable[str]) -> bool:
    """Windows-aware protected-name match.

    Trailing dots/spaces and ``:stream`` ADS suffixes name the same
    file on Windows; wildcard basenames (``*``/``?``/``[...]``)
    that could expand onto a protected name count as a hit (deny,
    not mere approval).  Garbage/shadow shapes read hit.
    """
    if type(basename) is not str or len(basename) > _MAX_NAME_CHARS \
            or _shadow(basename):
        return True
    names = _judged_names(protected)
    if names is None:
        return True
    name = _canonical(basename.strip().strip("\"'"))
    name = re.split(r"[\\/]", name)[-1].split(":", 1)[0].rstrip(". ")
    names = {re.split(r"[\\/]", n)[-1] for n in names}
    if "~" in name:
        stem, _, ext = name.partition(".")
        base = stem.split("~", 1)[0]
        if base and any(
                p.partition(".")[0].startswith(base)
                and p.partition(".")[2] == ext for p in names):
            return True
    # match-check: 8.3 short names (``DATASE~1`` =
    # ``data-secrets``) and reserved device + extension
    # (``con.txt`` = CON) name the protected file; judgement
    # delegates to the path_glob alias authority.
    from .path_glob import _reserved_alias_parts, _short_name_hit

    if any(_short_name_hit(name, p) or _short_name_hit(p, name)
           for p in names):
        return True
    name_variants = {name, _reserved_alias_parts([name])[0]}
    name_set = set(names)
    for p in names:
        name_set.add(_reserved_alias_parts([p])[0])
    if name_variants & name_set:
        return True
    # Brace expansion and POSIX classes are match syntax
    # fnmatch does not speak: ``*.{pem,key}`` and
    # ``[[:alpha:]]`` silently matched nothing (match-check).
    # Expand braces via the brace authority, translate POSIX
    # classes to ranges, then fnmatch both directions.

    def _expand(pattern):
        from .brace_expand import BraceExpandError, expand_brace_word

        try:
            expanded = expand_brace_word(pattern)
        except BraceExpandError:
            return [pattern]
        return expanded if expanded is not None else [pattern]

    _POSIX = {
        "alpha": "a-z", "digit": "0-9", "alnum": "a-z0-9",
        "upper": "a-z", "lower": "a-z", "xdigit": "0-9a-f",
        "space": r"\s", "blank": " \t", "word": "a-z0-9_",
        "punct": r"!-/:-@\[-`{-~", "cntrl": "", "print": "",
        "graph": "",
    }

    def _posix(pattern):
        def repl(match):
            neg, cls = match.group(1), match.group(2)
            body = _POSIX.get(cls)
            if body is None or not body:
                return match.group(0)
            return f"[!{body}]" if neg else f"[{body}]"

        return re.sub(r"\[\[:(\^?)([a-z]+):\]\]", repl, pattern)

    for variant in name_variants:
        for p in name_set:
            for pat in _expand(p):
                if fnmatch.fnmatchcase(variant, _posix(pat)):
                    return True
            for pat in _expand(variant):
                if any(ch in pat for ch in "*?[") and \
                        fnmatch.fnmatchcase(p, _posix(pat)):
                    return True
    return False


def dangerous_flag(token: Any, dangerous: Iterable[str]) -> bool:
    """Dangerous switch judgement incl. ``--force=true`` long forms."""
    if type(token) is not str or _shadow(token):
        return True
    names = _judged_names(dangerous)
    if names is None:
        return True
    head = _canonical(token.strip().strip("\"'")).split("=", 1)[0]
    head = head.replace("\u2013", "-").replace("\u2014", "-")
    if head in names or head in _DANGEROUS_LONG:
        return True
    return bool(_COMBINED_RF.match(head))
