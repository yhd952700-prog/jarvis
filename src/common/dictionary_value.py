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

import math
import re
import unicodedata
from typing import List, Mapping, Optional, Sequence, Tuple
from src.common.policy_value import JOINER_CHARS
from src.common.policy_value import CONTROL_FORMAT_SEPARATOR_CATEGORIES

#: Lexicon (sentiment) text bound; dictionary translation keeps
#: its own 5000 cap in translate_value.
MAX_LEXICON_TEXT_CHARS = 50000
MAX_DICTIONARY_BATCH_ITEMS = 100
#: Dictionary-check residual bounds (2026-12-26): direct
#: entrances were unbounded (huge text/table/value/joiner).
MAX_DICTIONARY_TEXT_CHARS = 5000
MAX_DICTIONARY_TABLE_ITEMS = 10000
MAX_DICTIONARY_KEY_CHARS = 500
MAX_DICTIONARY_VALUE_CHARS = 5000
MAX_DICTIONARY_JOINER_CHARS = 16
MAX_LEXICON_MULTIPLIER = 10.0
#: Confidence of a fully dictionary-covered translation.
FULL_DICTIONARY_CONFIDENCE = 0.9

_EDGE_PUNCT = " \t\r\n.,!?;:，。！？；：、\"'“”‘’()[]{}<>《》"


def _unsafe_text(plain: str) -> bool:
    """Shadow/control/secret text (dictionary-check-b).

    PUA/bidi/leading-mark/control text and plain or
    separator-split secrets rode every dictionary entrance
    and back out as translations; judgement delegates to the
    org authority. Newlines/tabs and internal ZWNJ/ZWJ
    (Persian/emoji joins) are real text and keep.
    """
    if not plain:
        return False
    from .org_value import _shadow_text, _split_secret

    if _shadow_text(plain) or _split_secret(plain):
        return True
    for index, char in enumerate(plain):
        if char in "\n\t\r":
            continue
        if char in JOINER_CHARS and 0 < index < len(plain) - 1 \
                and not plain[index - 1].isspace() \
                and not plain[index + 1].isspace():
            continue
        if unicodedata.category(char) in CONTROL_FORMAT_SEPARATOR_CATEGORIES:
            return True
    return False


def _plain_text_or_none(
        value: object, limit: int) -> Optional[str]:
    """True str within bound, no surrogates, plain copy so a
    str subclass cannot ride exploding methods downstream."""
    if not isinstance(value, str) \
            or str.__len__(value) > limit:
        return None
    plain = str.__str__(value)
    try:
        plain.encode("utf-8")
    except UnicodeEncodeError:
        return None
    if _unsafe_text(plain):
        return None
    return plain


def dictionary_text_or_none(value: object) -> Optional[str]:
    """Lexicon text: str within bound, else None (bool is not
    str; surrogate text refused, dictionary-check)."""
    return _plain_text_or_none(value, MAX_LEXICON_TEXT_CHARS)


def dictionary_batch_or_none(value: object) -> Optional[List[str]]:
    """Batch input: list/tuple within bound, every item judged
    lexicon text (junk items rode to per-item crashes); a bare
    string is one text, never an iterable of characters."""
    # Exact container (dictionary-check-b): an evil list
    # subclass crashed len()/iteration judgement.
    if type(value) not in (list, tuple):
        return None
    if len(value) > MAX_DICTIONARY_BATCH_ITEMS:
        return None
    items = []
    for item in value:
        checked = dictionary_text_or_none(item)
        if checked is None:
            return None
        items.append(checked)
    return items


def normalize_dictionary_key(value: object) -> str:
    """Lookup key: casefold, curly apostrophe, collapsed space,
    edge punctuation stripped. Non-str reads as empty.

    Fullwidth/NBSP spellings fold to the one key
    (dictionary-check-b: ``ｈｅｌｌｏ`` was a second identity
    beside ``hello`` and missed lookup); mixed-script
    homoglyph and format-char spellings are shadow keys and
    read empty, never a second entry. Accented keys keep
    their marks (``sí`` is not ``si``).
    """
    plain = _plain_text_or_none(value, MAX_DICTIONARY_KEY_CHARS)
    if plain is None:
        return ""
    if any(unicodedata.category(char) == "Cf"
           and char not in JOINER_CHARS for char in plain):
        return ""
    if any(char.isascii() and char.isalpha() for char in plain):
        from .principal_names import shadow_fold_text

        demarked = "".join(
            char for char in unicodedata.normalize("NFKD", plain)
            if not unicodedata.category(char).startswith("M")
            and char not in JOINER_CHARS).casefold()
        if shadow_fold_text(plain) != demarked:
            return ""
    text = unicodedata.normalize("NFKC", plain).casefold()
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
    if not isinstance(table, Mapping):
        return None
    plain_text = _plain_text_or_none(
        text, MAX_DICTIONARY_TEXT_CHARS)
    if plain_text is None:
        return None
    text = plain_text
    plain_joiner = _plain_text_or_none(
        joiner, MAX_DICTIONARY_JOINER_CHARS)
    joiner = plain_joiner if plain_joiner is not None else " "
    core, suffix = _core_and_suffix(text)
    if not core:
        return None
    try:
        if len(table) > MAX_DICTIONARY_TABLE_ITEMS:
            return None
        items = list(table.items())
    except Exception:
        return None
    if len(items) > MAX_DICTIONARY_TABLE_ITEMS:
        return None
    keys = {}
    for k, v in items:
        plain_value = _plain_text_or_none(
            v, MAX_DICTIONARY_VALUE_CHARS)
        if plain_value is None or not plain_value.strip():
            continue
        key = normalize_dictionary_key(k)
        # Duplicate normalized keys: first declaration wins,
        # never silent overwrite (dictionary-check).
        if key and key not in keys:
            keys[key] = plain_value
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
    negation scope cannot leak across sentences.

    Fullwidth words fold instead of vanishing, accented words
    stay whole (``café`` never truncates to ``caf``), curly
    apostrophes join contractions, and semicolon/colon/
    newline boundaries stop negation like periods do
    (dictionary-check-b). Commas keep a "," clause marker so
    negation cannot leak across a comma clause ("not good,
    great" -- sentiment-check-b).
    """
    plain = dictionary_text_or_none(text)
    if plain is None:
        return []
    folded = unicodedata.normalize("NFKC", plain).casefold()
    folded = folded.replace("’", "'").replace("‘", "'")
    tokens: List[str] = []
    for chunk in re.split(r"([.!?。！？;；:：\n\r]+|[,，、]+)", folded):
        if not chunk:
            continue
        if re.fullmatch(r"[,，、]+", chunk):
            tokens.append(",")
        elif re.fullmatch(r"[.!?。！？;；:：\n\r]+", chunk):
            tokens.append(".")
        else:
            tokens.extend(re.findall(
                r"[^\W\d_]+(?:'[^\W\d_]+)*", chunk))
    return tokens


def _multiplier_or_none(value: object) -> Optional[float]:
    # Exact numeric (dictionary-check-b): evil int/float
    # subclass hooks and giant ints never reach float().
    if type(value) not in (int, float):
        return None
    if type(value) is int and not (
            0 < value <= MAX_LEXICON_MULTIPLIER):
        return None
    number = float(value)
    if not math.isfinite(number) or not (
            0 < number <= MAX_LEXICON_MULTIPLIER):
        return None
    return number + 0.0


def lexicon_multiplier(
    words: Sequence[str], index: int,
    intensifiers: Mapping[str, float],
    diminishers: Mapping[str, float],
) -> float:
    """Intensifier/diminisher before a word; two-word phrases
    ("kind of", "sort of") match before single words. Junk
    words/index/tables/values read neutral 1.0, never crash
    or NaN/str multipliers (dictionary-check). Case/fullwidth
    spellings of words and table keys fold to the one entry
    (dictionary-check-b: ``Very``/``ｖｅｒｙ`` read neutral);
    evil containers/index read neutral, never crash.
    """
    if type(words) not in (list, tuple):
        return 1.0
    if type(index) is not int:
        return 1.0
    if not 0 <= index < len(words):
        return 1.0
    if not isinstance(intensifiers, Mapping) or not isinstance(
            diminishers, Mapping):
        return 1.0

    def judged_table(table):
        try:
            if len(table) > MAX_DICTIONARY_TABLE_ITEMS:
                return {}
            items = list(table.items())
        except Exception:
            return {}
        judged = {}
        for raw_key, raw_value in items:
            key = normalize_dictionary_key(raw_key)
            value = _multiplier_or_none(raw_value)
            if key and value is not None and key not in judged:
                judged[key] = value
        return judged

    judged_intensifiers = judged_table(intensifiers)
    judged_diminishers = judged_table(diminishers)

    def word_at(pos):
        return normalize_dictionary_key(words[pos]) or None

    if index >= 2:
        first, second = word_at(index - 2), word_at(index - 1)
        if first is not None and second is not None:
            phrase = f"{first} {second}"
            for table in (judged_diminishers, judged_intensifiers):
                if phrase in table:
                    return table[phrase]
    if index >= 1:
        prev = word_at(index - 1)
        if prev is not None:
            for table in (judged_intensifiers, judged_diminishers):
                if prev in table:
                    return table[prev]
    return 1.0


def dictionary_keyword_in_text(keyword: str, text: str) -> bool:
    """Whole-word keyword match, never substring ("use" must
    not match "usefulness").

    NBSP/fullwidth text folds to the keyword spelling and
    boundaries are Unicode letters/digits, so ``café``
    inside ``xcafé``/``caféx`` never matches
    (dictionary-check-b).
    """
    key = normalize_dictionary_key(keyword)
    plain = dictionary_text_or_none(text)
    if not key or plain is None:
        return False
    folded = unicodedata.normalize("NFKC", plain).casefold()
    folded = folded.replace("’", "'").replace("‘", "'")
    folded = " ".join(folded.split())
    pattern = r"(?<![^\W_])" + re.escape(key) + r"(?![^\W_])"
    return re.search(pattern, folded) is not None
