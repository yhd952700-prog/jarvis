"""BCP 47 language-tag parsing/standardization single exit.

Backed by langcodes (MIT); language *detection* stays with
``language_detect`` (py3langid) and locale *formatting* stays with
Babel (``locale_format``) -- this module only parses and standardizes
tags the caller already has.  Fail-closed: anything that is not a
valid tag returns ``None`` instead of a guessed parse.  Likely-subtag
maximization is deliberately not exposed: it invents script/territory
(e.g. ``x-twain`` -> ``x-twain-Latn-US``) the caller never stated.
"""

from __future__ import annotations

from langcodes import Language

_MAX_TAG_LENGTH = 64


def language_tag_info(tag: object) -> dict | None:
    """Standardize a BCP 47 tag and split its subtags, or ``None``."""
    if not isinstance(tag, str):
        return None
    if not tag or len(tag) > _MAX_TAG_LENGTH:
        return None
    if tag.strip() != tag or any(ord(ch) < 0x21 or ord(ch) == 0x7F for ch in tag):
        return None
    try:
        parsed = Language.get(tag)
    except Exception:
        return None
    if not parsed.is_valid():
        return None
    standardized = str(parsed)
    private_use = standardized.startswith("x-")
    return {
        "standardized": standardized,
        "language": None if private_use else parsed.language,
        "script": parsed.script,
        "territory": parsed.territory,
        "variants": list(parsed.variants or []),
        "extensions": list(parsed.extensions or []),
        "private_use": private_use,
    }
