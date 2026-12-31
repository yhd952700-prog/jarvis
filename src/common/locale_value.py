"""Locale judgement authority (locale-sweep 2026-12-26).

Single place for the locale judgements that had no authority:
account UI language, finance currency code, and BCP-47-style
language tags (translate target/source, simultaneous target,
Airtable userLocale). Junk never passes as a judgement: UI
language falls back to the shipped default, currency and tags
refuse (None). Already-safe surfaces stay where they are:
timezone in zoneinfo / the timezone sweep, translate empty
gates in the TS cores, life
currency via src/life/_common delegating here
(currency-sweep 2026-12-26), supported
translation language list in src/knowledge/translation.
"""
from __future__ import annotations

import re
import unicodedata
from typing import Any, Optional

#: Account UI languages (write gate and read fallback share this).
UI_LANGUAGES = ("zh", "en")
DEFAULT_UI_LANGUAGE = "zh"

#: Language-tag length cap; a tag is a code, not a sentence.
#: Unbounded target/source strings went straight into the
#: translation system prompt.
MAX_LANGUAGE_TAG_CHARS = 35

#: Undetermined/no-content/multiple/uncoded/reserved
#: primaries (ISO 639 special codes), never a language.
_RESERVED_PRIMARIES = frozenset(
    {"und", "zxx", "mul", "mis", "non"})
_TAG_RE = re.compile(
    r"[A-Za-z]{2,3}(?:[-_][A-Za-z0-9]{2,8})*")
_CURRENCY_RE = re.compile(r"[A-Z]{3}")


def ui_language_or_default(value: Any) -> str:
    """Known UI language normalized, else the shipped default.

    Stored junk was handed downstream as-is while stored junk
    timezone/theme already fell back; the write gate also
    rejected " EN " that the read side would have accepted
    verbatim. One judgement for both sides.
    """
    code = ui_language_or_none(value)
    return code if code is not None else DEFAULT_UI_LANGUAGE


def ui_language_or_none(value: Any) -> Optional[str]:
    """Known UI language normalized, else None (write gate)."""
    if type(value) is not str or len(value) > 64:
        return None
    # Fullwidth spelling is the same code (locale-check
    # 2026-12-28), as currency already canonicalized.
    code = unicodedata.normalize(
        "NFKC", value).strip().lower()
    if code in UI_LANGUAGES:
        return code
    # Regional/script forms denote the same UI language
    # (language-check-c 2026-12-28): stored "en-US" read
    # garbage and fell back to Chinese. Well-formed tag
    # primary only; junk/other languages still refuse.
    tag = language_tag_or_none(value)
    if tag is not None:
        primary = tag.split("-", 1)[0]
        if primary in UI_LANGUAGES:
            return primary
    return None


def currency_code_or_none(value: Any) -> Optional[str]:
    """Three-letter currency code normalized, else None.

    The finance ledger truncated with ``upper()[:3]``: "USDD"
    silently became USD, "us" became US, True became TRU and
    123 became "123" -- a different currency than asked, no
    error. Sole 3-alpha judgement; supplier offers,
    finance, life, cost tracker and Stripe parsing all
    route here or through their TS core gate
    (currency-sweep 2026-12-26).
    """
    if type(value) is not str or len(value) > 64:
        return None
    # Fullwidth spelling is the same code (tax-check C):
    # NFKC canonicalizes it instead of reading garbage.
    code = unicodedata.normalize(
        "NFKC", value).strip().upper()
    return code if _CURRENCY_RE.fullmatch(code) else None


def language_tag_or_none(value: Any) -> Optional[str]:
    """BCP-47-style language tag normalized, else None.

    Primary subtag 2-3 letters, then 2-8 alnum subtags;
    ``_`` folds to ``-``, primary lowercases, a 2-letter
    region uppercases, a 4-letter script title-cases
    ("ZH_cn" -> "zh-CN", "zh_hans_cn" -> "zh-Hans-CN").
    Sentences, numbers, bools and huge strings refuse: they
    are not language codes and must not reach a model prompt
    or an external API as one.
    """
    if type(value) is not str or len(value) > 64:
        return None
    tag = unicodedata.normalize("NFKC", value).strip()
    if not tag or len(tag) > MAX_LANGUAGE_TAG_CHARS:
        return None
    if not _TAG_RE.fullmatch(tag):
        return None
    parts = re.split(r"[-_]", tag)
    # Reserved/undetermined/private-use primaries are not a
    # language (language-check-c 2026-12-28): und/zxx/mul/
    # mis/non and qaa-qtz presented as Box/Stripe/translate/
    # STT language; OCR already reserved the same set.
    primary = parts[0].lower()
    if primary in _RESERVED_PRIMARIES or (
            len(primary) == 3 and "qaa" <= primary <= "qtz"):
        return None
    # Duplicate / disordered subtags are a second identity
    # (locale-check-b 2026-12-28): zh-CN-CN, zh-Hans-Hans and
    # zh-CN-Hans (script after region) rode beside the one
    # well-formed tag. One script, one region, script before
    # region, no subtag twice; extlang/variant order kept.
    folded = [part.lower() for part in parts[1:]]
    if len(set(folded)) != len(folded):
        return None
    scripts = [p for p in parts[1:]
               if len(p) == 4 and p.isalpha()]
    regions = [p for p in parts[1:]
               if (len(p) == 2 and p.isalpha())
               or (len(p) == 3 and p.isdigit())]
    if len(scripts) > 1 or len(regions) > 1:
        return None
    if scripts and regions and parts.index(scripts[0]) > \
            parts.index(regions[0]):
        return None
    normalized = [parts[0].lower()]
    for part in parts[1:]:
        if len(part) == 2 and part.isalpha():
            normalized.append(part.upper())
        elif len(part) == 4 and part.isalpha():
            normalized.append(part.title())
        else:
            normalized.append(part.lower())
    return "-".join(normalized)


def language_tags_or_empty(value: Any) -> list:
    """Language-tag list normalized/deduped, else empty.

    Stripe preferred_locales rode raw text beside this
    authority (language-check-b 2026-12-28): junk/"null"
    presented as locales, "en"/"EN"/fullwidth shadow
    duplicates coexisted, a 100-char string rode verbatim.
    Exact list, bounded scan, each entry judged by
    language_tag_or_none, duplicates by normalized identity.
    """
    if type(value) is not list:
        return []
    out = []
    for entry in value[:1000]:
        tag = language_tag_or_none(entry)
        if tag is not None and tag not in out:
            out.append(tag)
    return out


def language_tag_or_default(
        value: Any, default: Any = "zh") -> str:
    """Judged tag, else judged default, else "zh".

    A garbage default rode verbatim (language-check-c
    2026-12-28): secret-shaped/giant defaults presented as
    the language. The fallback is judged by the same
    authority, never trusted.
    """
    tag = language_tag_or_none(value)
    if tag is not None:
        return tag
    return language_tag_or_none(default) or "zh"


def stt_language_or_default(value: Any, default: str = "zh") -> str:
    """STT language: primary subtag of a well-formed tag, else default.

    Whisper takes ISO primary codes; "zh-CN"/"EN" and garbage
    forms went to the engine verbatim (language-sweep
    2026-12-26, merged into this authority). Region/script
    subtags do not change the recognition language; a
    well-formed unknown code passes for the engine to refuse
    honestly.
    """
    tag = language_tag_or_none(value)
    if tag is None:
        # Garbage default judged too (language-check-c):
        # giant/secret defaults rode to the engine verbatim.
        tag = language_tag_or_none(default) or "zh"
    return tag.split("-", 1)[0]


_COUNTRY_RE = re.compile(r"[A-Z]{2}")
_OCR_LANG_RE = re.compile(
    r"[a-z]{3}(?:_[a-z]+)?(?:\+[a-z]{3}(?:_[a-z]+)?)*")
#: Reserved/undetermined codes are not OCR languages.
_OCR_RESERVED = frozenset({"nul", "und", "non", "mis", "mul",
                           "zxx"})


def country_code_or_none(value: Any) -> Optional[str]:
    """Two-letter country code normalized, else None.

    Dropbox country rode raw text: fullwidth was a second
    identity beside "US", junk presented as a country
    (locale-check-b 2026-12-28). Same NFKC one-identity
    judgement as currency, two letters.
    """
    if type(value) is not str or len(value) > 64:
        return None
    code = unicodedata.normalize(
        "NFKC", value).strip().upper()
    return code if _COUNTRY_RE.fullmatch(code) else None


def ocr_language_or_none(value: Any) -> Optional[str]:
    """Tesseract language list normalized, else None.

    The OCR tool kept a local regex second judgement
    (locale-check-b 2026-12-28): fullwidth/upper/padded
    spellings read garbage while "eng+eng" duplicates and
    reserved "nul" passed the gate to the engine. One
    judgement here: exact str, NFKC one identity, bounded,
    no duplicate or reserved language.
    """
    if type(value) is not str or len(value) > 64:
        return None
    code = unicodedata.normalize(
        "NFKC", value).strip().lower()
    if not _OCR_LANG_RE.fullmatch(code):
        return None
    parts = code.split("+")
    if len(set(parts)) != len(parts):
        return None
    if any(part.split("_", 1)[0] in _OCR_RESERVED
           for part in parts):
        return None
    return code
