"""Sentiment judgement sweep 2026-12-26 red-first tests.

Defects: score normalization saturated both sides to 1.0 so
"good good good bad" read neutral with confidence 0.0;
negation words (no/never/cannot) were also negative lexicon
entries and intensifier "highly" a positive one, so modifiers
double-counted ("no bad" neutral, "not never good" mixed);
double negation read as single; negation leaked across a
contrast ("not good, but great"); negated emotions invented
the opposite emotion ("not angry" -> joy 1.0); emotion words
in two tables double-counted; aspect sentiment attributed a
whole sentence to every aspect in it; no-hit text (incl.
unsupported script) claimed neutral at confidence 1.0;
opinion-monitor probe ignored negation in both languages
(不满意 / not good counted positive), missed inflected forms
(failed/losses/profits), coerced non-str text, and crashed on
malformed entries/keywords; retail feedback matched sentiment
words as substrings (badge/whatever) and ignored negation.
Registration: docs/SENTIMENT-SWEEP-20261226.md
"""
import pytest


def _sentiment():
    from plugins.sentiment.sentiment_plugin import SentimentPlugin
    p = SentimentPlugin()
    assert p.initialize()
    assert p.activate()
    return p


def test_sentiment_scores_do_not_saturate_or_zero_confidence():
    s = _sentiment()
    r = s.analyze_sentiment("good good good bad")
    assert r.sentiment == "positive"
    assert r.scores["positive"] > r.scores["negative"] > 0
    assert r.compound_score > 0
    tie = s.analyze_sentiment("good but bad")
    assert tie.sentiment == "neutral"
    assert tie.confidence == 0.5
    assert abs(sum(tie.scores.values()) - 1.0) < 0.01
    single = s.analyze_sentiment("good")
    assert single.sentiment == "positive"
    assert 0.5 < single.confidence < 1.0


def test_sentiment_modifiers_are_not_scored_themselves():
    s = _sentiment()
    assert s.analyze_sentiment("no bad").sentiment == "positive"
    assert s.analyze_sentiment("never bad").sentiment == "positive"
    r = s.analyze_sentiment("highly good")
    assert r.positive_words == ["good"]
    r = s.analyze_sentiment("no good")
    assert r.sentiment == "negative"
    assert r.negative_words == ["good"]


def test_sentiment_double_negation_and_contrast_scope():
    s = _sentiment()
    assert s.analyze_sentiment("not not good").sentiment == "positive"
    assert s.analyze_sentiment("not never good").sentiment == "positive"
    assert s.analyze_sentiment(
        "not good, but great").sentiment == "positive"
    assert s.analyze_sentiment(
        "good, but not great").sentiment == "negative"


def test_sentiment_no_hit_is_honest_low_confidence():
    s = _sentiment()
    for sample in ("the table is wooden", "我很满意", "😍😍"):
        r = s.analyze_sentiment(sample)
        assert r.sentiment == "neutral"
        assert r.confidence == 0.5
        assert r.positive_words == [] and r.negative_words == []


def test_emotion_negation_invents_no_opposite():
    s = _sentiment()
    for text in ("not angry", "not happy", "not sad"):
        r = s.detect_emotions(text)
        assert r.primary_emotion == "neutral", text
    r = s.detect_emotions("happy but not angry")
    assert r.primary_emotion == "joy"
    assert r.emotions["anger"] == 0.0


def test_emotion_overlap_not_double_counted():
    s = _sentiment()
    r = s.detect_emotions("disgusted")
    assert r.primary_emotion == "disgust"
    assert r.emotions["anger"] == 0.0
    r = s.detect_emotions("amazing")
    assert abs(sum(r.emotions.values()) - 1.0) < 0.01
    # joy/surprise tie, split not doubled; shares are against
    # the neutral mass (emotion-sweep), so 1.5/(1.5+1.5+1).
    assert r.confidence == 0.375
    assert r.emotions["joy"] == r.emotions["surprise"] == 0.375


def test_aspect_clause_attribution():
    s = _sentiment()
    r = s.analyze_aspect(
        "The quality is great but the price is terrible.")
    assert r.aspects["quality"]["sentiment"] == "positive"
    assert r.aspects["price"]["sentiment"] == "negative"
    r = s.analyze_aspect(
        "The design is beautiful. The service is awful.")
    assert r.aspects["design"]["sentiment"] == "positive"
    assert r.aspects["service"]["sentiment"] == "negative"


def test_opinion_probe_negation_and_inflection():
    from src.ai.opinion_monitor import _lexicon_facts
    assert _lexicon_facts("不满意")["pos_zh"] == 0
    assert _lexicon_facts("不满意")["neg_zh"] == 1
    assert _lexicon_facts("没有增长")["pos_zh"] == 0
    assert _lexicon_facts("未盈利")["neg_zh"] == 1
    assert _lexicon_facts("没有亏损")["neg_zh"] == 0
    assert _lexicon_facts("not good")["pos_en"] == 0
    assert _lexicon_facts("not good")["neg_en"] == 1
    assert _lexicon_facts("no growth")["neg_en"] == 1
    assert _lexicon_facts("not bad")["pos_en"] == 1
    assert _lexicon_facts("failed losses")["neg_en"] == 2
    assert _lexicon_facts("profits")["pos_en"] == 1
    assert _lexicon_facts("goodness badge")["pos_en"] == 0
    # Distinct-word quirk preserved.
    assert _lexicon_facts("good good good")["pos_en"] == 1


def test_opinion_input_shape_fail_closed():
    from src.ai.opinion_monitor import (
        OpinionError, analyze_entries, sentiment)
    for junk in (123, ["good"], {"x": 1}, True):
        with pytest.raises(OpinionError):
            sentiment(junk)
    with pytest.raises(OpinionError):
        analyze_entries("abc", keywords=["a"])
    with pytest.raises(OpinionError):
        analyze_entries([123], keywords=["a"])
    with pytest.raises(OpinionError):
        analyze_entries([{"title": 5}], keywords=["a"])
    with pytest.raises(OpinionError):
        analyze_entries([{"title": "acme"}], keywords="acme")
    with pytest.raises(OpinionError):
        analyze_entries([{"title": "acme"}], keywords=[5])


def test_retail_feedback_whole_word_and_negation():
    from solutions.industry.retail.customer_experience import (
        CustomerExperienceSolution)
    sol = CustomerExperienceSolution.__new__(CustomerExperienceSolution)
    assert sol._analyze_feedback(
        "the badge is whatever", None)["sentiment"] == "neutral"
    assert sol._analyze_feedback(
        "not good at all", None)["sentiment"] == "negative"
    assert sol._analyze_feedback(
        "great quality, thank you", None)["sentiment"] == "positive"
    assert sol._analyze_feedback(
        "goodness gracious", None)["sentiment"] == "neutral"
