"""Emotion judgement sweep 2026-12-26 (docs/EMOTION-SWEEP-20261226.md).

Defects pinned here, all reproduced before the fix:
- one weak emotion word claimed confidence 1.0 ("fun" ->
  joy 1.0) and the emotions dict changed shape (neutral-only
  dict vs six-emotion dict without neutral);
- diminishers were dropped on the emotion path ("slightly
  angry" scored exactly like "angry");
- Chinese emotion words and emotion emoji found no evidence
  at all and read neutral;
- emotion_triage owner-profiling refusal was bypassed by
  casing/whitespace ("Owner", " owner ", "HUGHES") and a
  duplicated message id entered the queue twice.
"""
import pytest


def _sentiment():
    from plugins.sentiment.sentiment_plugin import SentimentPlugin
    plugin = SentimentPlugin()
    plugin.initialize()
    plugin.activate()
    return plugin


def test_single_weak_word_not_certain_and_shape_stable():
    s = _sentiment()
    r = s.detect_emotions("fun")
    assert r.primary_emotion == "joy"
    assert r.confidence < 1.0
    assert set(r.emotions) == {
        "joy", "anger", "sadness", "fear", "surprise",
        "disgust", "neutral"}
    assert abs(sum(r.emotions.values()) - 1.0) < 0.01
    empty = s.detect_emotions("the table is wooden")
    assert empty.primary_emotion == "neutral"
    assert empty.confidence == 0.5
    assert set(empty.emotions) == set(r.emotions)
    strong = s.detect_emotions("furious rage, absolutely angry")
    assert strong.primary_emotion == "anger"
    assert strong.confidence > r.confidence


def test_emotion_diminisher_applies():
    s = _sentiment()
    plain = s.detect_emotions("angry")
    slight = s.detect_emotions("slightly angry")
    kind_of = s.detect_emotions("kind of angry")
    assert slight.emotions["anger"] < plain.emotions["anger"]
    assert kind_of.emotions["anger"] < plain.emotions["anger"]
    assert slight.primary_emotion == "anger"


def test_chinese_and_emoji_emotion_evidence():
    s = _sentiment()
    assert s.detect_emotions("我今天很开心").primary_emotion == "joy"
    assert s.detect_emotions("他非常生气").primary_emotion == "anger"
    assert s.detect_emotions("心里很难过").primary_emotion == "sadness"
    assert s.detect_emotions("有点害怕").primary_emotion == "fear"
    assert s.detect_emotions("太惊讶了").primary_emotion == "surprise"
    assert s.detect_emotions("这个味道真恶心").primary_emotion == "disgust"
    # Negated Chinese emotion is absence, never the opposite.
    assert s.detect_emotions("我不开心").primary_emotion == "neutral"
    assert s.detect_emotions("没有生气").primary_emotion == "neutral"
    assert s.detect_emotions("别难过").primary_emotion == "neutral"
    assert s.detect_emotions("😡😡").primary_emotion == "anger"
    assert s.detect_emotions("😢").primary_emotion == "sadness"
    assert s.detect_emotions("😱").primary_emotion == "fear"
    assert s.detect_emotions("🎉😀").primary_emotion == "joy"


def test_emotion_triage_owner_refusal_not_bypassed():
    from src.intelligence import recommend_intent
    from src.intelligence._common import IntelError
    for kind in ("owner", "Owner", " owner ", "HUGHES", "Self"):
        with pytest.raises(IntelError, match="owner emotion"):
            recommend_intent.emotion_triage(
                "s1", messages=[{"id": "x", "subject_kind": kind,
                                 "sentiment_score": -0.9}])
    out = recommend_intent.emotion_triage(
        "s1", messages=[{"id": "a", "subject_kind": "customer",
                         "sentiment_score": -0.9}])
    assert out["queue"][0]["priority"] == "human_first"


def test_emotion_triage_duplicate_id_refused():
    from src.intelligence import recommend_intent
    from src.intelligence._common import IntelError
    with pytest.raises(IntelError, match="duplicate"):
        recommend_intent.emotion_triage(
            "s1", messages=[
                {"id": "m1", "sentiment_score": -0.9},
                {"id": "m1", "sentiment_score": 0.5}])
