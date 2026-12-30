"""Word stemming single exit.

Backed by snowballstemmer (BSD-3-Clause), the Snowball project's
generated stemmers for 36 languages -- used directly as a library,
no stemming rules reimplemented here.  Language *detection* stays
with ``language_detect`` (py3langid) and tokenization stays with the
caller: this module only stems single tokens the caller already has.
Fail-closed: an unknown language, or any token that is not a single
alphabetic word, returns ``None`` for the whole batch instead of a
partial or guessed result.  Words are casefolded before stemming
(the library expects lowercase and silently leaves ``RUNNING``
unstemmed); the original casing is not returned.
"""

from __future__ import annotations

import snowballstemmer

_ALGORITHMS = frozenset(snowballstemmer.algorithms())
_MAX_WORDS = 1000
_MAX_WORD_LENGTH = 128


def stem_words(words: object, language: object = "english") -> dict | None:
    """Stem a batch of single tokens in one language, or ``None``."""
    if not isinstance(language, str) or language not in _ALGORITHMS:
        return None
    if not isinstance(words, (list, tuple)):
        return None
    if not 1 <= len(words) <= _MAX_WORDS:
        return None
    cleaned = []
    for word in words:
        if not isinstance(word, str):
            return None
        if not word or len(word) > _MAX_WORD_LENGTH:
            return None
        if word.strip() != word or any(
            ch.isspace() or ord(ch) < 0x20 or ord(ch) == 0x7F for ch in word
        ):
            return None
        if not any(ch.isalpha() for ch in word):
            return None
        cleaned.append(word.casefold())
    try:
        stems = snowballstemmer.stemmer(language).stemWords(cleaned)
    except Exception:
        return None
    if len(stems) != len(cleaned) or any(not stem for stem in stems):
        return None
    return {"language": language, "stems": list(stems)}
