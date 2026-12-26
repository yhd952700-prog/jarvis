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
"""
from __future__ import annotations

import re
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


def negation_parity(
    words: Sequence[str], index: int, negation_words,
    *, window: int = 3,
) -> bool:
    """True when an odd number of negations govern ``index``.

    Same sentence only ("." marker stops the scan), same clause
    only (a contrast word stops it), double negation cancels
    ("not never good" is positive).
    """
    count = 0
    for i in range(index - 1, max(-1, index - window - 1), -1):
        word = words[i]
        if word == "." or word in CONTRAST_WORDS:
            break
        if word in negation_words:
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
    pos = max(0.0, float(pos_score))
    neg = max(0.0, float(neg_score))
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
    """
    hits = [(emotion, table[word])
            for emotion, table in emotion_words.items()
            if word in table]
    if not hits:
        return []
    strongest = max(weight for _, weight in hits)
    winners = [emotion for emotion, weight in hits
               if weight == strongest]
    share = strongest / len(winners)
    return [(emotion, share) for emotion in winners]


_CLAUSE_SPLIT = re.compile(
    r"(?<=[.!?;。！？；])\s+|\s*,\s*(?=(?:but|however|yet)\b)"
    r"|\s+(?:but|however|yet)\s+", re.IGNORECASE)


def split_clauses(text: str) -> List[str]:
    """Split text into judgement clauses.

    Sentences and contrast clauses are separate evidence:
    "quality is great but price is terrible" must attribute
    great to quality and terrible to price, not average the
    whole sentence into both aspects.
    """
    return [part.strip() for part in _CLAUSE_SPLIT.split(text)
            if part and part.strip()]


def polarity_counts(
    text: str, positive_words, negative_words, negation_words,
) -> Tuple[int, int]:
    """Whole-word polarity counts with negation flipping.

    Substrings never count (badge/whatever/goodness), a
    negated positive counts negative and vice versa, double
    negation cancels, contrast ends negation scope.
    """
    from src.common.dictionary_value import lexicon_tokens

    words = lexicon_tokens(text)
    pos = neg = 0
    for i, word in enumerate(words):
        if word in positive_words:
            if negation_parity(words, i, negation_words):
                neg += 1
            else:
                pos += 1
        elif word in negative_words:
            if negation_parity(words, i, negation_words):
                pos += 1
            else:
                neg += 1
    return pos, neg
