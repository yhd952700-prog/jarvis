"""Dictionary judgement authority (dictionary-sweep 2026-12-26).

One place decides dictionary lookup and lexicon input shape.
Before this, the translate plugin exact-matched the whole
lowercased string (punctuated known phrases missed), fell back
word-by-word only for English sources (supported zh->en pairs
refused any non-exact phrase), and returned unknown text at
0.9 confidence; the sentiment lexicon crashed on non-str text,
iterated bare-string batches per character, let negation cross
sentence boundaries (negation parity/scope now judged by
sentiment_value), never matched multi-word diminishers
("kind of"), and matched aspect keywords as substrings
("use" inside "usefulness").
"""
from __future__ import annotations

import re
import unicodedata
from typing import List, Mapping, Optional, Sequence, Tuple

#: Lexicon (sentiment) text bound; dictionary translation keeps
#: its own 5000 cap in translate_value.
MAX_LEXICON_TEXT_CHARS = 50000
MAX_DICTIONARY_BATCH_ITEMS = 100
#: Confidence of a fully dictionary-covered translation.
FULL_DICTIONARY_CONFIDENCE = 0.9

_EDGE_PUNCT = " \t\r\n.,!?;:，。！？；：、\"'“”‘’()[]{}<>《》"


def dictionary_text_or_none(value: object) -> Optional[str]:
    """Lexicon text: str within bound, else None (bool is not str)."""
    if not isinstance(value, str):
        return None
    if len(value) > MAX_LEXICON_TEXT_CHARS:
        return None
    return value


def dictionary_batch_or_none(value: object) -> Optional[List[object]]:
    """Batch input: list/tuple within bound; a bare string is
    one text, never an iterable of characters."""
    if not isinstance(value, (list, tuple)):
        return None
    if len(value) > MAX_DICTIONARY_BATCH_ITEMS:
        return None
    return list(value)


def normalize_dictionary_key(value: object) -> str:
    """Lookup key: casefold, curly apostrophe, collapsed space,
    edge punctuation stripped. Non-str reads as empty."""
    if not isinstance(value, str):
        return ""
    text = unicodedata.normalize("NFC", value).casefold()
    text = text.replace("’", "'").replace("‘", "'")
    return " ".join(text.strip(_EDGE_PUNCT).split())


def _core_and_suffix(text: str) -> Tuple[str, str]:
    stripped = text.strip()
    suffix = ""
    while stripped and stripped[-1] in _EDGE_PUNCT.strip():
        suffix = stripped[-1] + suffix
        stripped = stripped[:-1]
    return stripped.strip(_EDGE_PUNCT), suffix


def translate_dictionary(
    table: Mapping[str, str], text: str, *, joiner: str,
) -> Optional[Tuple[str, float]]:
    """Greedy longest-phrase dictionary translation.

    Returns (translated, confidence) with confidence scaled by
    the share of source characters the dictionary actually
    covered, or None when nothing matched -- unknown text is
    never dressed up as a translation. Unknown words inside a
    partially covered text are kept verbatim and lower the
    confidence. Spaced text segments by words (phrases first);
    unspaced text segments by longest key substring (zh).
    """
    # Table shape judged (translate-check 2026-12-26): a list
    # table crashed on .items, container/number values crashed
    # on suffix concat (token fields riding). Junk entries are
    # skipped, never dressed as translations.
    if not isinstance(table, Mapping) or not isinstance(text, str):
        return None
    try:
        text.encode("utf-8")
    except UnicodeEncodeError:
        return None
    if not isinstance(joiner, str):
        joiner = " "
    core, suffix = _core_and_suffix(text)
    if not core:
        return None
    try:
        items = list(table.items())
    except Exception:
        return None
    keys = {}
    for k, v in items:
        if not isinstance(v, str) or not v:
            continue
        try:
            v.encode("utf-8")
        except UnicodeEncodeError:
            continue
        key = normalize_dictionary_key(k)
        if key:
            keys[key] = v
    if not keys:
        return None
    exact = keys.get(normalize_dictionary_key(core))
    if exact is not None:
        return exact + suffix, FULL_DICTIONARY_CONFIDENCE

    parts: List[str] = []
    hit_chars = 0
    total_chars = 0
    if " " in core.strip():
        words = core.split()
        max_words = max(len(k.split()) for k in keys)
        i = 0
        while i < len(words):
            matched = None
            for span in range(min(max_words, len(words) - i), 0, -1):
                candidate = normalize_dictionary_key(
                    " ".join(words[i:i + span]))
                if candidate in keys:
                    matched = (span, keys[candidate], candidate)
                    break
            if matched is None:
                word = normalize_dictionary_key(words[i])
                parts.append(words[i].strip(_EDGE_PUNCT))
                total_chars += len(word)
                i += 1
            else:
                span, value, candidate = matched
                parts.append(value)
                hit_chars += len(candidate.replace(" ", ""))
                total_chars += len(candidate.replace(" ", ""))
                i += span
    else:
        max_len = max(len(k) for k in keys)
        i = 0
        while i < len(core):
            if core[i].isspace() or core[i] in _EDGE_PUNCT:
                i += 1
                continue
            matched = None
            for span in range(min(max_len, len(core) - i), 0, -1):
                candidate = normalize_dictionary_key(core[i:i + span])
                if candidate in keys:
                    matched = (span, keys[candidate])
                    break
            if matched is None:
                parts.append(core[i])
                total_chars += 1
                i += 1
            else:
                span, value = matched
                parts.append(value)
                hit_chars += span
                total_chars += span
                i += span
    if hit_chars == 0 or total_chars == 0:
        return None
    confidence = round(
        FULL_DICTIONARY_CONFIDENCE * hit_chars / total_chars, 3)
    return joiner.join(p for p in parts if p) + suffix, confidence


def lexicon_tokens(text: str) -> List[str]:
    """Word tokens with "." sentence-boundary markers kept, so
    negation scope cannot leak across sentences."""
    tokens: List[str] = []
    for chunk in re.split(r"([.!?。！？]+)", text.casefold()):
        if not chunk:
            continue
        if re.fullmatch(r"[.!?。！？]+", chunk):
            tokens.append(".")
        else:
            tokens.extend(re.findall(r"[a-z']+", chunk))
    return tokens


def lexicon_multiplier(
    words: Sequence[str], index: int,
    intensifiers: Mapping[str, float],
    diminishers: Mapping[str, float],
) -> float:
    """Intensifier/diminisher before a word; two-word phrases
    ("kind of", "sort of") match before single words."""
    if index >= 2:
        phrase = f"{words[index - 2]} {words[index - 1]}"
        if phrase in diminishers:
            return diminishers[phrase]
        if phrase in intensifiers:
            return intensifiers[phrase]
    if index >= 1:
        prev = words[index - 1]
        if prev in intensifiers:
            return intensifiers[prev]
        if prev in diminishers:
            return diminishers[prev]
    return 1.0


def dictionary_keyword_in_text(keyword: str, text: str) -> bool:
    """Whole-word keyword match, never substring ("use" must
    not match "usefulness")."""
    key = normalize_dictionary_key(keyword)
    if not key:
        return False
    pattern = r"(?<![a-z0-9])" + re.escape(key) + r"(?![a-z0-9])"
    return re.search(pattern, text.casefold()) is not None
