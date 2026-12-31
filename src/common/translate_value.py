"""Translation judgement authority (translate-sweep 2026-12-26).

Single place for the translation judgements that had no
authority. Language-tag form itself stays in
``src.common.locale_value`` (one tag judgement, not two);
this module judges what a tag *means* for translation:

* ``auto`` is a source-only value: target "auto" reached the
  model translation prompt ("translate from X to auto") and
  the simultaneous chain verbatim.
* A supported-language set resolves a normalized tag to the
  supported code it denotes ("ZH_cn" -> "zh-CN", "en-US" ->
  "en", bare "zh" -> "zh-CN", "zh-HK" -> "zh-TW"); the
  dictionary plugin exact-matched verbatim and rejected all
  of those while accepting garbage source languages.
* Dictionary text / batch / cache bounds: the plugin had no
  text cap (the voice surface caps at 5000), batch iterated
  a bare string per character, and junk ``cache_size``
  config crashed or unbounded the cache.

Already-safe surfaces stay where they are: translate
empty/length/provider gates in the TS voice-translate core,
simultaneous gates in its TS core, STT language in
locale_value, supported-language display list in
src/knowledge/translation (no consumer judgement).
"""
from __future__ import annotations

from typing import Any, Iterable, Optional

from src.common.locale_value import language_tag_or_none
from src.common.policy_value import int_in_range_or_none
from src.common.policy_value import CONTROL_FORMAT_CATEGORIES

#: Same text cap as the voice translation surface.
MAX_TRANSLATE_TEXT_CHARS = 5000
#: Batch item cap; each item is separately text-capped.
MAX_TRANSLATE_BATCH_ITEMS = 100
#: Cache entry bound for the dictionary plugin.
MAX_TRANSLATE_CACHE_SIZE = 10000
DEFAULT_TRANSLATE_CACHE_SIZE = 1000
#: Provider reply bound; a container reply was str()-repr'd into
#: the translation (token fields riding), unbounded replies
#: rode straight to the caller.
MAX_TRANSLATED_TEXT_CHARS = 50000
#: Segment batch bound; each segment is one provider call.
MAX_TRANSLATE_SEGMENTS = 1000

#: Segment timing bound (7 days of seconds); a 1e308 end rode
#: into translated subtitles (translate-check-e 2026-12-28).
MAX_TRANSLATE_SEGMENT_SECONDS = 7 * 86400
#: Speaker index bound; huge indices read unknown.
MAX_TRANSLATE_SPEAKER = 1023

# Chinese region subtags that denote Traditional Chinese;
# bare/other-region zh denotes Simplified (the shipped
# dictionary tables are zh-CN / zh-TW).
_ZH_TRADITIONAL_REGIONS = {"TW", "HK", "MO"}


def translate_target_or_none(value: Any) -> Optional[str]:
    """Translation target tag normalized, else None.

    "auto" (any case/spacing) refuses: it is only ever a
    source value, never a language to translate into.
    """
    tag = language_tag_or_none(value)
    if tag is None or tag == "auto":
        return None
    return tag


def translate_source_or_none(value: Any) -> Optional[str]:
    """Translation source: "auto" normalized, tag, else None."""
    # Exact type + NFKC (language-check 2026-12-28): evil str
    # hooks crashed, fullwidth auto read garbage.
    if type(value) is str and len(value) <= 64:
        import unicodedata

        if unicodedata.normalize(
                "NFKC", value).strip().lower() == "auto":
            return "auto"
    return language_tag_or_none(value)


def supported_translate_language_or_none(
    value: Any, supported: Iterable[str]
) -> Optional[str]:
    """Resolve a tag to a supported code, else None.

    Exact normalized match first, then the primary subtag
    ("en-US" -> "en", "ja-JP" -> "ja"), then bare/region
    Chinese ("zh" -> "zh-CN", "zh-HK" -> "zh-TW") when the
    supported set carries those codes. Garbage, bools,
    numbers and sentences refuse via the tag authority.
    """
    tag = translate_target_or_none(value)
    if tag is None:
        return None
    # Supported shape judged (translate-check-c 2026-12-28):
    # None crashed, a bare string iterated per character, an
    # unbounded iterable scanned forever, evil str codes rode
    # their hooks. Exact containers, bounded, plain copies.
    if type(supported) not in (list, tuple, set, frozenset, dict):
        return None
    if len(supported) > 1000:
        return None
    # Supported codes normalized by the same tag authority
    # (translate-check-e): "ZH-CN"/"en_US"/"EN" installed codes
    # never matched the normalized tag and read uninstalled.
    codes = set()
    for code in supported:
        normalized = language_tag_or_none(
            str.__str__(code) if isinstance(code, str) else code)
        if normalized is not None:
            codes.add(normalized)
    if tag in codes:
        return tag
    primary, _, rest = tag.partition("-")
    if primary in codes:
        return primary
    if primary == "zh":
        subtags = [part.upper() for part in rest.split("-") if part]
        # Script beats region (translate-check-c): zh-Hant read
        # Simplified, zh-Hans-TW must stay Simplified.
        if "HANT" in subtags:
            candidate = "zh-TW"
        elif "HANS" in subtags:
            candidate = "zh-CN"
        elif subtags and subtags[0] in _ZH_TRADITIONAL_REGIONS:
            candidate = "zh-TW"
        else:
            candidate = "zh-CN"
        if candidate in codes:
            return candidate
        return None
    # Sole regional variant (translate-check-e): en-GB with
    # only en-US installed read uninstalled. Resolve only when
    # exactly one same-primary code exists and scripts match
    # exactly -- ambiguous regionals and a different script
    # (sr-Latn vs sr-Cyrl) never guess.

    def _script(code: str) -> Optional[str]:
        for part in code.split("-")[1:]:
            if len(part) == 4 and part.isalpha():
                return part.title()
        return None

    same_primary = [code for code in codes
                    if code.partition("-")[0] == primary]
    if len(same_primary) == 1 \
            and _script(same_primary[0]) == _script(tag):
        return same_primary[0]
    return None


def _zh_traditional(tag: str) -> bool:
    parts = [part.upper() for part in tag.split("-")[1:]]
    if "HANT" in parts:
        return True
    if "HANS" in parts:
        return False
    return bool(parts) and parts[0] in _ZH_TRADITIONAL_REGIONS


def same_translate_language(source: Any, target: Any) -> bool:
    """Same language for translation, script-aware.

    Sole authority (translate-check-e): the Argos tool kept a
    local zh-script copy (second judgement) and read sr-Latn
    -> sr-Cyrl as same-language identity. Same primary is
    same unless scripts differ (explicit script subtags, or
    zh Simplified vs Traditional). "auto"/garbage is never
    same as anything.
    """
    src = translate_target_or_none(source)
    dst = translate_target_or_none(target)
    if src is None or dst is None:
        return False
    if src == dst:
        return True
    src_primary = src.partition("-")[0]
    if src_primary != dst.partition("-")[0]:
        return False
    if src_primary == "zh":
        return _zh_traditional(src) == _zh_traditional(dst)

    def _script(code: str) -> Optional[str]:
        for part in code.split("-")[1:]:
            if len(part) == 4 and part.isalpha():
                return part.title()
        return None

    src_script, dst_script = _script(src), _script(dst)
    if src_script and dst_script and src_script != dst_script:
        return False
    return True


def translate_model_or_none(value: Any) -> Optional[str]:
    """Result model name: exact plain text or empty, else None.

    Evil str hooks crashed result construction and bidi/
    secret/PUA model names rode out as facts
    (translate-check-e). Empty is the honest fallback.
    """
    if type(value) is not str or len(value) > 200:
        return None
    if (type(value) is str and value == ""):
        return ""
    from src.common.org_value import _shadow_text, _split_secret

    if _shadow_text(value) or _split_secret(value):
        return None
    import unicodedata

    if any(unicodedata.category(ch) in CONTROL_FORMAT_CATEGORIES
           for ch in value):
        return None
    try:
        value.encode("utf-8")
    except UnicodeEncodeError:
        return None
    return value


def translate_segment_bounds_or_none(
        start: Any, end: Any) -> Optional[tuple]:
    """Segment seconds: exact finite numbers in range, else None.

    Giant ints crashed float conversion, evil number hooks
    crashed comparison, a 1e308 end rode into subtitles
    (translate-check-e). -0.0 normalizes to 0.0.
    """
    import math

    bounds = []
    for value in (start, end):
        if type(value) is int:
            if not 0 <= value <= MAX_TRANSLATE_SEGMENT_SECONDS:
                return None
            bounds.append(float(value))
        elif type(value) is float:
            if not math.isfinite(value) or not (
                    0 <= value <= MAX_TRANSLATE_SEGMENT_SECONDS):
                return None
            bounds.append(value + 0.0)
        else:
            return None
    if bounds[0] > bounds[1]:
        return None
    return bounds[0], bounds[1]


def translate_speaker_or_none(value: Any) -> Optional[int]:
    """Speaker index: exact int in range, else None (unknown)."""
    return int_in_range_or_none(value, 0, MAX_TRANSLATE_SPEAKER)


def translate_cache_size_or_default(
    value: Any, default: int = DEFAULT_TRANSLATE_CACHE_SIZE
) -> int:
    """Cache size: strict int in [1, MAX], else ``default``.

    Junk config ("big", -5, 0, True, NaN, 10**9) crashed
    eviction comparison or unbounded the cache; a bad size
    keeps the shipped default instead.
    """
    # Exact int + bounded default (translate-check-c): evil
    # int hooks crashed comparison, a junk default (10**9)
    # unbounded the cache it was meant to bound.
    safe_default = (default if type(default) is int
                    and 1 <= default <= MAX_TRANSLATE_CACHE_SIZE
                    else DEFAULT_TRANSLATE_CACHE_SIZE)
    if type(value) is not int:
        return safe_default
    if 1 <= value <= MAX_TRANSLATE_CACHE_SIZE:
        return value
    return safe_default


def translate_text_or_none(value: Any) -> Optional[str]:
    """Source text: true str within cap, no surrogates, else None.

    Containers/numbers/bools were str()-repr'd into the model
    prompt (``"['SECRET']"`` translated as text); surrogate
    text cannot be encoded to any provider.
    """
    if not isinstance(value, str):
        return None
    if len(value) > MAX_TRANSLATE_TEXT_CHARS:
        return None
    # Plain copy (translate-check-c): evil str encode hooks
    # crashed judgement and rode downstream.
    plain = str.__str__(value)
    # Shadow/control text refused (translate-check-e): NUL/BEL/
    # bidi/PUA/leading-mark source rode into the model prompt
    # and provider; ZWNJ/ZWJ/newlines/tabs are real text.
    if plain:
        import unicodedata

        from src.common.org_value import _shadow_text

        if _shadow_text(plain):
            return None
        for char in plain:
            if char in "\n\t\r\u200c\u200d":
                continue
            if unicodedata.category(char) in CONTROL_FORMAT_CATEGORIES:
                return None
    try:
        plain.encode("utf-8")
    except UnicodeEncodeError:
        return None
    return plain


def translated_text_or_none(value: Any) -> Optional[str]:
    """Provider reply: true non-empty str within bound, else None.

    A dict/list reply was str()-repr'd and returned as the
    translation; junk reads as no translation, never repr.
    """
    if not isinstance(value, str):
        return None
    # Plain copy first (translate-check-c): evil strip hooks
    # crashed. Bidi/format controls refuse: a provider reply
    # carrying U+202E spoofs displayed order; ZWNJ/ZWJ and
    # newlines/tabs are real text and stay.
    text = str.__str__(value).strip()
    if not text or len(text) > MAX_TRANSLATED_TEXT_CHARS:
        return None
    import unicodedata

    for char in text:
        if char in "\n\t\u200c\u200d":
            continue
        if unicodedata.category(char) in CONTROL_FORMAT_CATEGORIES:
            return None
    # PUA/leading-mark and secret/split-secret replies refused
    # (translate-check-e): a provider echoing a key, plain or
    # separator-split, rode out as the translation.
    from src.common.org_value import _shadow_text, _split_secret

    if _shadow_text(text) or _split_secret(text):
        return None
    try:
        text.encode("utf-8")
    except UnicodeEncodeError:
        return None
    return text
