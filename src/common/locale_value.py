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
    return code if code in UI_LANGUAGES else None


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
    normalized = [parts[0].lower()]
    for part in parts[1:]:
        if len(part) == 2 and part.isalpha():
            normalized.append(part.upper())
        elif len(part) == 4 and part.isalpha():
            normalized.append(part.title())
        else:
            normalized.append(part.lower())
    return "-".join(normalized)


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
        return default
    return tag.split("-", 1)[0]
