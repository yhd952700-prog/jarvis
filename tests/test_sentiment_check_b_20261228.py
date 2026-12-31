"""Sentiment-check-b residual shapes (2026-12-28).

Probe-proven: inf evidence fabricated NaN confidence, giant/
evil/str evidence crashed or rode; shadow/fullwidth emotion
and polarity identities read as second/absent entries and a
fullwidth owner bypassed triage refusal; negation leaked
across a comma clause; barely/hardly/scarcely double-counted
as negation+diminisher (barely bad read positive); aspect
clauses never split on though or unspaced sentence marks;
Chinese negation was bypassed by an invisible glyph and
repeated Chinese emotion evidence was uncapped.
Registration: docs/SENTIMENT-CHECK-B-20261228.md
"""
import math


def _plugin():
    from plugins.sentiment.sentiment_plugin import SentimentPlugin
    p = SentimentPlugin()
    assert p.initialize() and p.activate()
    return p


def test_evidence_garbage_never_fabricates_or_crashes():
    from src.common.emotion_value import emotion_shares
    from src.common.sentiment_value import (
        emotion_evidence, sentiment_shares)

    class EvilFloat(float):
        def __float__(self):
            raise RuntimeError("evil")

    for junk in (float("inf"), float("nan"), 10 ** 400, "5",
                 True, EvilFloat(1.0), -5.0):
        label, conf, scores, compound = sentiment_shares(junk, 0)
        assert label == "neutral" and conf == 0.5
        assert all(math.isfinite(v) for v in scores.values())
        assert math.isfinite(compound)
        primary, conf, emotions = emotion_shares({"joy": junk})
        assert primary == "neutral" and conf == 0.5
        assert all(math.isfinite(v) for v in emotions.values())
        assert emotion_evidence(
            "x", {"joy": {"x": junk}}) == []
    # Legitimate evidence still judges.
    assert sentiment_shares(2.0, 0)[0] == "positive"
    assert emotion_shares({"joy": 3.0})[0] == "joy"


def test_shadow_identities_fold_to_one():
    from src.common.emotion_value import emotion_shares, is_owner_subject
    from src.common.sentiment_value import (
        emotion_evidence, polarity_counts)
    assert emotion_shares({"ＪＯＹ": 3.0})[0] == "joy"
    assert emotion_shares({"Joy": 3.0})[0] == "joy"
    assert emotion_evidence(
        "ＨＡＰＰＹ", {"joy": {"happy": 3.0}}) == [("joy", 3.0)]
    assert polarity_counts(
        "good", {"ＧＯＯＤ"}, {"bad"}, {"not"}) == (1, 0)
    assert polarity_counts(
        "not good", {"good"}, {"bad"}, {"ＮＯＴ"}) == (0, 1)
    # A word in both polarity tables is ambiguous evidence,
    # never silently positive.
    assert polarity_counts(
        "good", {"good"}, {"good"}, {"not"}) == (0, 0)
    for owner in ("ｏｗｎｅｒ", "ＯＷＮＥＲ", "own\u200ber",
                  "own\ue000er", "\u043ewner", " owner "):
        assert is_owner_subject(owner), owner
    assert not is_owner_subject("customer")


def test_negation_stops_at_comma_and_barely_only_diminishes():
    p = _plugin()
    r = p.analyze_sentiment("not good, great")
    assert "great" in r.positive_words
    assert "good" in r.negative_words
    assert p.analyze_sentiment("barely good").sentiment == "positive"
    assert p.analyze_sentiment("barely bad").sentiment == "negative"
    assert p.analyze_sentiment("hardly good").sentiment == "positive"
    # Real negation still flips.
    assert p.analyze_sentiment("not good").sentiment == "negative"


def test_aspect_clauses_split_though_and_unspaced_marks():
    from src.common.sentiment_value import split_clauses
    assert len(split_clauses(
        "quality is great though price is terrible")) == 2
    assert len(split_clauses(
        "quality is great;price is terrible")) == 2
    assert len(split_clauses(
        "quality is great.price is terrible")) == 2
    # Decimals are not sentence boundaries.
    assert split_clauses("price is 3.5 dollars") == [
        "price is 3.5 dollars"]
    p = _plugin()
    r = p.analyze_aspect(
        "The quality is great though the price is terrible")
    assert r.aspects["quality"]["sentiment"] == "positive"
    assert r.aspects["price"]["sentiment"] == "negative"


def test_chinese_negation_shadow_and_repeat_cap():
    from src.ai.opinion_monitor import _lexicon_facts
    from src.common.emotion_value import text_emotion_evidence
    for text in ("不\u200b开心", "不\ue000开心", "不　开心"):
        assert text_emotion_evidence(text).get("joy", 0) == 0, text
    assert text_emotion_evidence("开心").get("joy") == 3.0
    # Repetition emphasis is capped like emoji (3x), never
    # unbounded saturation.
    assert text_emotion_evidence("开心" * 100)["joy"] == 9.0
    for text in ("不\u200b满意", "不\ue000满意"):
        facts = _lexicon_facts(text)
        assert facts["pos_zh"] == 0 and facts["neg_zh"] == 1, text
    assert _lexicon_facts("满意")["pos_zh"] == 1


def test_junk_containers_and_indices_fail_closed():
    from src.common.sentiment_value import (
        emotion_evidence, negation_parity, polarity_counts,
        split_clauses)
    assert negation_parity("notgood", 1, {"not"}) is False
    assert negation_parity(["not", "good"], -1, {"not"}) is False
    assert negation_parity(["not", "good"], True, {"not"}) is False
    assert negation_parity(
        ["not", "good"], 1, {"not"}, window=10 ** 9) is False
    assert negation_parity(["not", "good"], 1, {"not"}) is True
    assert polarity_counts("good", "good", set(), set()) == (0, 0)
    assert emotion_evidence("x", {"joy": "bad"}) == []
    assert emotion_evidence("x", "bad") == []
    assert split_clauses(123) == []
    assert split_clauses("good. bad") == ["good.", "bad"]
