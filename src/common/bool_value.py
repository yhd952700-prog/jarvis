"""Boolean judgement.

Single authority for boolean normalization of
untyped values is the TS core ``bool.value``
(sidecar/src/bool-value-judgement.ts,
dual-engine 330 batch A): stored/config/safety
flags coerced with ``bool(value)`` read the
string ``"false"`` as True -- host allowlist
``allow_shell``, pump gate ``allow``, plugin
``approved``, audit ``verified``, CORS
``allow_credentials`` and channel/skill/budget
``enabled`` all turned ON; env switches spelled
``!= "0"`` had the same hole.  Filter params
keep their ``None``-default shape in
``filter_value.parse_bool_filter``, delegating
here.  Invalid/missing yields the caller's
default, so safety call sites fail closed by
passing ``False`` (approval-required sites pass
``True`` when the key is present).

This module keeps probes only (kind plus typed
fact: real bool, float() repr string for
numbers, sha256 of the strip+casefold word for
strings; originals never cross IPC).  Core
unavailable reads the caller's default, never
a fabricated verdict.  Former Python judgement
and word tables deleted.
"""
from __future__ import annotations

import hashlib
import unicodedata
from typing import Any, Optional


# bool-check-c/d: shadow spellings of a judged word
# (invisible insertion, fullwidth/homoglyph letters incl.
# capitals, combining dressing, invisible fillers, heavy
# padding, spaced/dotted/hyphenated letters, leet digits)
# hashed as garbage and landed on the caller default -- a
# default-on switch read "false<ZWSP>" / "F\u0410LSE" /
# "f alse" / "fals3" as ON.  Canonicalize the probe word
# before hashing; the word table/verdict stays in the TS
# core.  Homoglyph folding is the one shadow authority in
# principal_names (principal-check-h), not a second table.
_MAX_BOOL_RAW = 1 << 20
_LEET = {"0": "o", "1": "l", "3": "e", "4": "a",
         "5": "s", "7": "t"}
_SEPARATORS = frozenset(" .-_/")
import re as _re
_NUMERIC = _re.compile(
    r"^[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)"
    r"(?:[eE][+-]?[0-9]+)?$")


def judged_bool_word(value: Any) -> Optional[str]:
    """Canonical switch word, or None when not a bounded word.

    Edge whitespace is scanned without copying the padding
    (total scan bounded); the core must stay short.
    Invisible/format/combining dressing and fillers drop,
    fullwidth/homoglyph letters fold to ASCII, split/leet
    spellings compact, and numeric spellings of 0/1 read
    as 0/1, so a recognizable spelling reads as itself.
    Surrogates/noncharacters stay invalid, never dressing.
    """
    if type(value) is not str or len(value) > _MAX_BOOL_RAW:
        return None
    start, end = 0, len(value)
    while start < end and value[start].isspace():
        start += 1
    while end > start and value[end - 1].isspace():
        end -= 1
    if end - start > 256:
        return None
    core = value[start:end]
    for ch in core:
        if unicodedata.category(ch) == "Cs" \
                or "\ufdd0" <= ch <= "\ufdef" \
                or (ord(ch) >= 0xFFFE
                    and (ord(ch) & 0xFFFE) == 0xFFFE):
            return None
    from src.common.principal_names import shadow_fold_text

    chars = []
    for ch in shadow_fold_text(core):
        if unicodedata.category(ch) == "Cc":
            continue
        if unicodedata.category(ch) == "Nd":
            ch = str(unicodedata.decimal(ch))
        chars.append(ch)
    word = "".join(chars).strip()
    if _NUMERIC.match(word):
        try:
            number = float(word)
        except (ValueError, OverflowError):
            return word or None
        if number == 0:
            return "0"
        if number == 1:
            return "1"
        return word
    if any(ch.isalpha() for ch in word):
        word = "".join(
            _LEET.get(ch, ch) for ch in word
            if ch not in _SEPARATORS)
    return word or None


def _fact(value: Any):
    """Probe: kind + typed fact; verdict in TS."""
    if value is None:
        return {"kind": "none", "value": None}
    # cors-check-b: exact types only -- evil str strip/casefold
    # and evil int __float__ hooks forged True verdicts.
    if type(value) is bool:
        return {"kind": "bool", "value": value}
    if type(value) is str:
        # flag-check: bounded core only -- a huge word was
        # stripped, casefolded and hashed unbounded;
        # surrogates crashed the encode.  bool-check-c:
        # canonical word, so shadow/padded spellings of a
        # judged word hash as that word, never as garbage
        # landing on a default-on caller.
        word = judged_bool_word(value)
        if word is None:
            return {"kind": "invalid", "value": None}
        try:
            digest = hashlib.sha256(
                word.encode("utf-8")).hexdigest()
        except (UnicodeEncodeError, ValueError):
            return {"kind": "invalid", "value": None}
        return {"kind": "word", "value": digest}
    if type(value) in (int, float):
        try:
            return {"kind": "number",
                    "value": repr(float(value))}
        except OverflowError:
            return {"kind": "invalid", "value": None}
    return {"kind": "invalid", "value": None}


def parse_bool_or_none(value: Any) -> Optional[bool]:
    """Boolean value, or None when missing/invalid.

    Accepts real bools, int/float 0/1, and the usual
    string spellings (case/whitespace-insensitive).
    Anything else -- including NaN, other numbers,
    containers -- is invalid.  Core unavailable
    also reads None (caller default), fail closed.
    """
    from src.dual_engine.bool_value_judgement import judge

    try:
        verdict = judge("parse_bool", "global_legacy", {
            "value": _fact(value),
        })
    except Exception:
        return None
    # flag-check: exact verdict shape -- an evil dict get()
    # or bool subclass must not forge the parsed verdict.
    parsed = dict.get(verdict, "parsed") \
        if type(verdict) is dict else None
    return parsed if type(parsed) is bool else None


def parse_bool(value: Any, default: bool = False) -> bool:
    """Boolean value, or ``default`` when missing/invalid.

    flag-check: a garbage default was returned verbatim --
    ``parse_bool("garbage", "false")`` read truthy ON.  Only
    an exact ``True`` default reads True.
    """
    parsed = parse_bool_or_none(value)
    return (default is True) if parsed is None else parsed


__all__ = ["judged_bool_word", "parse_bool",
           "parse_bool_or_none"]
