"""Sentiment judgement authority (sentiment-sweep 2026-12-26).

One place decides how lexicon sentiment evidence is judged,
shared by the sentiment plugin, the opinion-monitor probe and
the retail feedback analyser. Before this, each surface judged
its own way and each was wrong differently: plugin scores
saturated both sides to 1.0 ("good good good bad" read neutral
at confidence 0.0), negation words were also negative lexicon
entries so modifiers double-counted ("no bad" neutral),
double negation read as single, negation leaked across a
contrast ("not good, but great"), negated emotions invented
the opposite emotion ("not angry" -> joy 1.0), emotion words
present in two tables double-counted, aspect sentiment
attributed a whole sentence to every aspect in it, no-hit
text claimed neutral at confidence 1.0, the opinion probe
ignored negation in English and Chinese (not good / 不满意
counted positive) and missed inflected forms, and retail
feedback matched sentiment words as substrings (badge,
whatever) ignoring negation.

Lexicon tables stay with their owners (plugin tables, opinion
probe table); this module only judges: negation parity and
scope, modifier exclusion, score shares, emotion evidence
splitting, clause splitting, and whole-word polarity counts.
Input-shape bounds stay with dictionary_value.

Sentiment-check-b (2026-12-28) residual shapes: garbage
evidence (inf/giant/evil/str/bool) fabricated NaN confidence
or crashed, shadow/fullwidth identities read as second or
absent entries, negation leaked across a comma clause,
aspect clauses never split on "though" or unspaced sentence
marks, and Chinese negation was bypassed by an invisible
glyph between marker and word.
"""
from __future__ import annotations

import math
import re
import unicodedata
from typing import Dict, List, Mapping, Sequence, Tuple

#: Words that end a negation scope: what follows a contrast is
#: judged on its own ("not good, but great" -- great is not
#: negated; "good, but not great" -- great is).
CONTRAST_WORDS = frozenset({"but", "however", "yet", "though"})

#: Neutral evidence mass in score shares: one average lexicon
#: word. Keeps a single hit below confidence 1.0 and lets
#: repeated evidence outweigh opposing evidence instead of
#: both sides saturating.
NEUTRAL_MASS = 1.0

#: Confidence when the lexicon found no evidence at all, or
#: evidence ties exactly: a coin flip, never certainty.
NO_EVIDENCE_CONFIDENCE = 0.5

#: Evidence bound: lexicon text is capped at 50000 chars and
#: the strongest weighted word is single digits, so honest
#: evidence stays far below this. Anything beyond it is
#: garbage and reads as no evidence, never saturation.
MAX_EVIDENCE = 1_000_000.0
_MAX_TABLE_ITEMS = 10000
_MAX_NEGATION_WINDOW = 10


def evidence_or_zero(value: object) -> float:
    """Exact finite bounded evidence, else 0.0.

    inf fabricated NaN confidence/scores, a giant int crashed
    float(), an evil float subclass hook rode through, and
    str/bool evidence was silently accepted
    (sentiment-check-b). Negative evidence is no evidence;
    -0.0 normalizes to 0.0.
    """
    if type(value) not in (int, float):
        return 0.0
    if type(value) is int and not 0 < value <= MAX_EVIDENCE:
        return 0.0
    number = float(value)
    if not math.isfinite(number) or not 0 < number <= MAX_EVIDENCE:
        return 0.0
    return number + 0.0


def fold_identity(value: object) -> str:
    """Judgement spelling of a lexicon identity.

    Fullwidth/homoglyph/invisible/PUA spellings are the same
    identity, never a second one beside it (a fullwidth
    "owner" bypassed triage refusal, a fullwidth emotion key
    read as no evidence). Delegates the shadow fold to the
    principal authority; judgement only, stored text is
    never rewritten. Non-str / oversized reads empty.
    """
    if type(value) is not str or len(value) > 500:
        return ""
    from src.common.principal_names import (
        shadow_fold_text, strip_shadow_glyphs)
    folded = shadow_fold_text(strip_shadow_glyphs(value))
    return " ".join(folded.strip(" \t\r\n.,!?;:").split())


def judged_word_set(words: object) -> frozenset:
    """Folded identity set from a lexicon table; junk reads
    empty, a bare string is never iterated per character."""
    if type(words) not in (list, tuple, set, frozenset):
        return frozenset()
    if len(words) > _MAX_TABLE_ITEMS:
        return frozenset()
    return frozenset(
        folded for folded in (fold_identity(w) for w in words)
        if folded)


def shadow_stripped_text(text: object) -> str:
    """Text with invisible/PUA glyphs dropped for judgement
    scans, so a marker hidden behind one still governs the
    word after it ("不<ZWSP>满意" is negated, never positive).
    Exact str only; judgement only, never stored."""
    if type(text) is not str:
        return ""
    out = []
    for char in text:
        category = unicodedata.category(char)
        if category in ("Cf", "Co", "Cn", "Zl", "Zp"):
            continue
        if category == "Zs":
            out.append(" ")
        else:
            out.append(char)
    return "".join(out)


def negation_parity(
    words: Sequence[str], index: int, negation_words,
    *, window: int = 3,
) -> bool:
    """True when an odd number of negations govern ``index``.

    Same sentence only ("." marker stops the scan), same clause
    only (a contrast word or comma marker stops it --
    "not good, great" does not negate great), double negation
    cancels ("not never good" is positive). Junk words/index/
    window read unnegated, never crash or wrap around.
    """
    if type(words) not in (list, tuple):
        return False
    if type(index) is not int or not 0 <= index < len(words):
        return False
    if type(window) is not int or not 0 < window <= _MAX_NEGATION_WINDOW:
        return False
    negations = judged_word_set(negation_words)
    count = 0
    for i in range(index - 1, max(-1, index - window - 1), -1):
        word = words[i]
        if word in (".", ","):
            break
        folded = fold_identity(word)
        if folded in CONTRAST_WORDS:
            break
        if folded and folded in negations:
            count += 1
    return count % 2 == 1


def sentiment_shares(
    pos_score: float, neg_score: float,
) -> Tuple[str, float, Dict[str, float], float]:
    """Judge raw positive/negative evidence sums.

    Returns (label, confidence, scores, compound). Scores are
    evidence shares against NEUTRAL_MASS and sum to 1; compound
    is (pos-neg)/(pos+neg+NEUTRAL_MASS) in (-1, 1). No evidence
    or an exact tie is neutral at NO_EVIDENCE_CONFIDENCE --
    mixed or absent evidence never claims certainty, and a
    tie never reports confidence 0.
    """
    pos = evidence_or_zero(pos_score)
    neg = evidence_or_zero(neg_score)
    denom = pos + neg + NEUTRAL_MASS
    scores = {
        "positive": round(pos / denom, 3),
        "negative": round(neg / denom, 3),
        "neutral": round(NEUTRAL_MASS / denom, 3),
    }
    compound = round((pos - neg) / denom, 3)
    if pos > neg:
        return "positive", scores["positive"], scores, compound
    if neg > pos:
        return "negative", scores["negative"], scores, compound
    return "neutral", NO_EVIDENCE_CONFIDENCE, scores, compound


def emotion_evidence(
    word: str, emotion_words: Mapping[str, Mapping[str, float]],
) -> List[Tuple[str, float]]:
    """Split one word's emotion evidence across its tables.

    A word listed under several emotions (amazing: joy and
    surprise) contributes its strongest weight once, split
    evenly -- never double-counted at full weight in each.
    Shadow/fullwidth word, emotion and table-key spellings
    fold to the one identity; garbage weights (inf/NaN/
    giant/evil/negative) are no evidence, never a crash or
    NaN share (sentiment-check-b).
    """
    folded_word = fold_identity(word)
    if not folded_word or not isinstance(emotion_words, Mapping):
        return []
    try:
        if len(emotion_words) > _MAX_TABLE_ITEMS:
            return []
        tables = list(emotion_words.items())
    except Exception:
        return []
    hits = []
    seen_emotions = set()
    for emotion, table in tables:
        folded_emotion = fold_identity(emotion)
        # A duplicate folded emotion table is one table,
        # never a second winner splitting the share again;
        # a garbage first spelling never poisons a judged
        # later one (emotion-check).
        if not folded_emotion or folded_emotion in seen_emotions \
                or not isinstance(table, Mapping):
            continue
        try:
            if len(table) > _MAX_TABLE_ITEMS:
                continue
            entries = list(table.items())
        except Exception:
            continue
        for key, weight in entries:
            if fold_identity(key) == folded_word:
                judged = evidence_or_zero(weight)
                if judged > 0:
                    hits.append((folded_emotion, judged))
                    seen_emotions.add(folded_emotion)
                    break
    if not hits:
        return []
    strongest = max(weight for _, weight in hits)
    winners = [emotion for emotion, weight in hits
               if weight == strongest]
    share = strongest / len(winners)
    return [(emotion, share) for emotion in winners]


_CLAUSE_SPLIT = re.compile(
    r"(?<=[.!?;。！？；])(?=\s|[^\W\d_])"
    r"|\s*,\s*(?=(?:but|however|yet|though)\b)"
    r"|\s+(?:but|however|yet|though)\s+", re.IGNORECASE)


def split_clauses(text: str) -> List[str]:
    """Split text into judgement clauses.

    Sentences and contrast clauses are separate evidence:
    "quality is great but price is terrible" must attribute
    great to quality and terrible to price, not average the
    whole sentence into both aspects. "though" contrasts and
    unspaced sentence marks split too; decimals do not
    (sentiment-check-b).
    """
    if type(text) is not str:
        return []
    plain = str.__str__(text)
    return [part.strip() for part in _CLAUSE_SPLIT.split(plain)
            if part and part.strip()]


def polarity_counts(
    text: str, positive_words, negative_words, negation_words,
) -> Tuple[int, int]:
    """Whole-word polarity counts with negation flipping.

    Substrings never count (badge/whatever/goodness), a
    negated positive counts negative and vice versa, double
    negation cancels, contrast/comma ends negation scope.
    Shadow/fullwidth table spellings fold to the one
    identity; a word in both tables is ambiguous evidence
    and counts for neither side (sentiment-check-b).
    """
    from src.common.dictionary_value import lexicon_tokens

    positive = judged_word_set(positive_words)
    negative = judged_word_set(negative_words)
    words = lexicon_tokens(text)
    pos = neg = 0
    for i, word in enumerate(words):
        folded = fold_identity(word)
        in_pos = folded in positive
        in_neg = folded in negative
        if in_pos == in_neg:
            continue
        negated = negation_parity(words, i, negation_words)
        if in_pos != negated:
            pos += 1
        else:
            neg += 1
    return pos, neg
