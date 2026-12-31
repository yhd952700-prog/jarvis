"""Emotion judgement authority (emotion-sweep 2026-12-26).

One place decides how emotion evidence is judged, shared by
the sentiment plugin's detect_emotions and the emotion
triage probe. Before this, each surface judged its own way
and each was wrong differently: one weak word claimed
confidence 1.0 ("fun" -> joy 1.0) because shares were
normalized over hits only with no neutral mass, the
emotions dict changed shape between the neutral case
({"neutral": 1.0}) and a hit (six emotions, no neutral),
diminishers were dropped on the emotion path ("slightly
angry" scored exactly like "angry"), Chinese emotion words
and emotion emoji found no evidence at all, and the triage
owner-profiling refusal was bypassed by casing or
whitespace ("Owner", " owner ") while a duplicated message
id entered the queue twice.

English lexicon tables stay with their owner (the plugin);
negation parity/scope and the neutral mass stay with
sentiment_value. This module only judges: evidence shares
against the neutral mass, Chinese/emoji emotion evidence
(negated Chinese emotion is absence, never the opposite),
and who counts as the owner for triage refusal.
"""
from __future__ import annotations

from typing import Dict, Mapping, Tuple

from src.common.sentiment_value import (
    NEUTRAL_MASS,
    NO_EVIDENCE_CONFIDENCE,
    evidence_or_zero,
    fold_identity,
    shadow_stripped_text,
)

#: The six judged emotions, in table order. Primary ties
#: resolve in this order deterministically; the confidence
#: still reports the tied share, never certainty.
EMOTIONS = ("joy", "anger", "sadness", "fear", "surprise",
            "disgust")

#: Chinese emotion words. Chinese has no word spacing, so
#: evidence is a longest-first non-overlapping scan; a
#: negation marker tight against the word ("不开心",
#: "没有生气", "别难过") makes it absence, never the
#: opposite emotion. "非常" is an intensifier, not the
#: negation "非".
ZH_EMOTION_WORDS: Dict[str, Dict[str, float]] = {
    "joy": {"开心": 3.0, "高兴": 3.0, "快乐": 3.0, "喜悦": 3.0,
            "兴奋": 3.0, "愉快": 2.5, "幸福": 3.0},
    "anger": {"生气": 3.0, "愤怒": 3.5, "恼火": 3.0, "气愤": 3.0,
              "发火": 3.0, "火大": 2.5},
    "sadness": {"难过": 3.0, "伤心": 3.0, "悲伤": 3.0, "失落": 2.5,
                "哭泣": 2.5, "流泪": 2.5, "委屈": 2.5},
    "fear": {"害怕": 3.0, "恐惧": 3.0, "惊恐": 3.5, "担心": 2.0,
             "焦虑": 2.5, "紧张": 2.0},
    "surprise": {"惊讶": 3.0, "吃惊": 3.0, "震惊": 3.0, "意外": 2.0,
                 "没想到": 2.5},
    "disgust": {"恶心": 3.0, "厌恶": 3.0, "反感": 2.5, "讨厌": 2.5},
}

_ZH_NEGATIONS = ("没有", "并非", "不", "没", "别", "未")

#: Degree negation tight against the word is absence too
#: ("不太开心" / "不是很开心" / "没那么开心" counted as
#: joy, emotion-check). Longest first.
_ZH_DEGREE_NEGATIONS = (
    "不是很", "不怎么", "没那么", "并不太", "不是太",
    "不一定", "不太", "未必", "没多", "不很")

#: Chinese modifiers scale evidence like the English
#: intensifier/diminisher tables ("有点生气" scored exactly
#: like "非常生气", emotion-check). Longest first.
_ZH_INTENSIFIERS = {
    "非常": 1.5, "特别": 1.5, "十分": 1.5, "超级": 1.5,
    "超": 1.5, "太": 1.3, "很": 1.3, "真": 1.3,
}
_ZH_DIMINISHERS = {
    "有点": 0.7, "有些": 0.7, "稍微": 0.7, "略微": 0.7,
    "一点": 0.7,
}

#: Same bound as the dictionary lexicon text cap; the scan
#: was unbounded (2M chars took 27s, emotion-check).
MAX_EMOTION_TEXT_CHARS = 50000

#: Emotion emoji. Repetition is emphasis with a cap: the
#: same emoji counts at most three times.
EMOJI_EMOTIONS: Dict[str, Tuple[str, float]] = {
    "😀": ("joy", 2.5), "😄": ("joy", 2.5), "😂": ("joy", 2.5),
    "🥰": ("joy", 2.5), "😍": ("joy", 2.5), "🎉": ("joy", 2.0),
    "😡": ("anger", 3.0), "😠": ("anger", 2.5), "🤬": ("anger", 3.0),
    "😢": ("sadness", 3.0), "😭": ("sadness", 3.0),
    "😔": ("sadness", 2.5),
    "😱": ("fear", 3.0), "😨": ("fear", 2.5), "😰": ("fear", 2.5),
    "😲": ("surprise", 2.5), "😮": ("surprise", 2.0),
    "🤢": ("disgust", 3.0), "🤮": ("disgust", 3.0),
}

_EMOJI_REPEAT_CAP = 3


def emotion_shares(
    scores: Mapping[str, float],
) -> Tuple[str, float, Dict[str, float]]:
    """Judge raw per-emotion evidence sums.

    Returns (primary, confidence, emotions). Emotions always
    carries all six emotions plus neutral, shares against
    NEUTRAL_MASS summing to 1 -- one weak word can no longer
    claim confidence 1.0, and the dict shape never changes.
    No evidence is neutral at NO_EVIDENCE_CONFIDENCE.
    """
    # Garbage evidence reads zero and shadow/fullwidth keys
    # fold to the one emotion (sentiment-check-b: inf made
    # NaN confidence, a giant int crashed, "ＪＯＹ" read as
    # no evidence). First judged spelling wins.
    judged = {}
    if isinstance(scores, Mapping):
        try:
            items = list(scores.items())[:10000]
        except Exception:
            items = []
        for key, value in items:
            folded = fold_identity(key)
            # A garbage first spelling never poisons a judged
            # later one ({"joy": inf, "ＪＯＹ": 3} read
            # neutral, emotion-check): first judged wins.
            if folded in EMOTIONS and not judged.get(folded):
                judged[folded] = evidence_or_zero(value)
    evidence = {e: judged.get(e, 0.0) for e in EMOTIONS}
    total = sum(evidence.values())
    denom = total + NEUTRAL_MASS
    emotions = {e: round(evidence[e] / denom, 3) for e in EMOTIONS}
    emotions["neutral"] = round(NEUTRAL_MASS / denom, 3)
    if total <= 0:
        return "neutral", NO_EVIDENCE_CONFIDENCE, emotions
    primary = max(EMOTIONS, key=lambda e: evidence[e])
    return primary, emotions[primary], emotions


def _zh_prefix(text: str, start: int) -> str:
    return text[max(0, start - 6):start].rstrip()


def _zh_negated(text: str, start: int) -> bool:
    prefix = _zh_prefix(text, start)
    if any(prefix.endswith(marker)
           for marker in _ZH_DEGREE_NEGATIONS):
        return True
    # 特别/分别 end in 别 but are never the negation 别
    # ("特别开心" read as no joy, emotion-check).
    if prefix.endswith(("非常", "特别", "分别")):
        return False
    return any(prefix.endswith(marker) for marker in _ZH_NEGATIONS)


def _zh_multiplier(text: str, start: int) -> float:
    prefix = _zh_prefix(text, start)
    for table in (_ZH_DIMINISHERS, _ZH_INTENSIFIERS):
        for word in sorted(table, key=len, reverse=True):
            if prefix.endswith(word):
                return table[word]
    return 1.0


def text_emotion_evidence(text: str) -> Dict[str, float]:
    """Chinese-word and emoji emotion evidence in ``text``.

    English words are the plugin lexicon's job; this scan
    only adds what tokenization cannot see. Negated Chinese
    emotion contributes nothing.
    """
    scores: Dict[str, float] = {}
    if type(text) is not str or not text \
            or len(text) > MAX_EMOTION_TEXT_CHARS:
        return scores
    # An invisible/PUA glyph between a negation marker and
    # the emotion word must not hide the negation, and Zs
    # variants read as plain spaces (sentiment-check-b).
    text = shadow_stripped_text(text)
    words = sorted(
        ((word, emotion, weight)
         for emotion, table in ZH_EMOTION_WORDS.items()
         for word, weight in table.items()),
        key=lambda item: -len(item[0]))
    # Repetition emphasis caps like emoji: the same word
    # counts at most three times, never unbounded saturation.
    word_counts: Dict[str, int] = {}
    index = 0
    while index < len(text):
        for word, emotion, weight in words:
            if text.startswith(word, index):
                # Negated repeats are absence; they never
                # exhaust the positive repeat cap
                # ("不开心" x3 then "开心" read neutral).
                if not _zh_negated(text, index):
                    word_counts[word] = \
                        word_counts.get(word, 0) + 1
                    if word_counts[word] <= _EMOJI_REPEAT_CAP:
                        scores[emotion] = scores.get(
                            emotion, 0.0) + weight * \
                            _zh_multiplier(text, index)
                index += len(word)
                break
        else:
            index += 1
    counts: Dict[str, int] = {}
    for index, char in enumerate(text):
        hit = EMOJI_EMOTIONS.get(char)
        if hit is None:
            continue
        counts[char] = counts.get(char, 0) + 1
        if counts[char] <= _EMOJI_REPEAT_CAP:
            emotion, weight = hit
            scores[emotion] = scores.get(emotion, 0.0) + \
                weight * _zh_multiplier(text, index)
    return scores


#: Subject kinds that are the owner himself. Emotion triage
#: is customer-service sorting only; profiling the owner is
#: refused, and casing or whitespace must not bypass that.
OWNER_SUBJECT_KINDS = frozenset({
    "owner", "hughes", "self", "king ye", "叶宏达",
    "老板", "主人", "机主",
})


def is_owner_subject(subject: object) -> bool:
    """True when a triage subject_kind names the owner.

    Folded (sentiment authority) so "Owner", " owner ", a
    fullwidth/homoglyph/invisible spelling refuse exactly
    like "owner" (sentiment-check-b). Non-strings are not
    owner kinds; the caller probes them as before.
    """
    folded = fold_identity(subject)
    # "the owner" and a namespaced "human:owner" name the
    # same owner (emotion-check); the last segment judges.
    if folded.startswith("the "):
        folded = folded[4:]
    folded = folded.replace("/", ":").rsplit(":", 1)[-1].strip()
    return folded in OWNER_SUBJECT_KINDS
