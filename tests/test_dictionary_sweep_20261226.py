"""Dictionary judgement sweep 2026-12-26 red-first tests.

Defects: dictionary translation missed punctuated known phrases,
returned unknown text at 0.9 confidence, and refused supported
zh->en pairs for any non-exact phrase; sentiment lexicon crashed
on non-str, iterated bare-string batches per character, let
negation cross sentence boundaries, never matched multi-word
diminishers, and aspect keywords matched as substrings.
Registration: docs/DICTIONARY-SWEEP-20261226.md
"""
import pytest


def _translate():
    from plugins.translate.translate_plugin import TranslatePlugin
    p = TranslatePlugin()
    assert p.initialize()
    assert p.activate()
    return p


def _sentiment():
    from plugins.sentiment.sentiment_plugin import SentimentPlugin
    p = SentimentPlugin()
    assert p.initialize()
    assert p.activate()
    return p


def test_dictionary_punctuation_and_phrase_lookup():
    p = _translate()
    r = p.translate_text("Hello, thanks.", "zh-CN", source_language="en")
    assert r.translated_text.startswith("你好谢谢")
    assert r.confidence == 0.9
    r = p.translate_text("hello world!", "zh-CN", source_language="en")
    assert r.translated_text.startswith("你好，世界")
    assert r.confidence == 0.9


def test_dictionary_unknown_never_fake_confidence():
    p = _translate()
    with pytest.raises(ValueError):
        p.translate_text("zxqw", "zh-CN", source_language="en")
    r = p.translate_text("hello zxqw", "zh-CN", source_language="en")
    assert "你好" in r.translated_text and "zxqw" in r.translated_text
    assert r.confidence < 0.9


def test_dictionary_zh_pair_segmentation():
    p = _translate()
    for text in ("你好谢谢", "你好 谢谢", "你好吗？"):
        r = p.translate_text(text, "en", source_language="zh-CN")
        assert r.translated_text
        assert r.confidence > 0
    assert "hello" in p.translate_text(
        "你好谢谢", "en", source_language="zh-CN").translated_text


def test_sentiment_input_and_batch_judgement():
    s = _sentiment()
    for junk in (123, None, True, ["good"]):
        with pytest.raises(ValueError):
            s.analyze_sentiment(junk)
        with pytest.raises(ValueError):
            s.detect_emotions(junk)
    with pytest.raises(ValueError):
        s.batch_analyze("good")
    with pytest.raises(ValueError):
        s.batch_analyze(["good"] * 101)
    assert [r.sentiment for r in s.batch_analyze(["good", "bad"])] == [
        "positive", "negative"]


def test_sentiment_negation_sentence_boundary_and_diminisher():
    s = _sentiment()
    assert s.analyze_sentiment("not good").sentiment == "negative"
    assert s.analyze_sentiment("not. good").sentiment == "positive"
    from src.common.dictionary_value import lexicon_multiplier
    assert lexicon_multiplier(
        ["kind", "of", "good"], 2, s.INTENSIFIERS,
        s.DIMINISHERS) == 0.8
    diminished = s.analyze_sentiment("kind of good a b c d e f")
    intensified = s.analyze_sentiment("very very good a b c d e f")
    assert diminished.compound_score < intensified.compound_score


def test_sentiment_aspect_keyword_word_boundary():
    s = _sentiment()
    result = s.analyze_aspect("The usefulness is hardly good.")
    assert "usability" not in result.aspects
    result = s.analyze_aspect("The quality is good.")
    assert result.aspects["quality"]["phrases"]
