"""Dictionary residual check 2026-12-26 red-first tests.

dictionary-sweep/translate-check covered phrase lookup, coverage
confidence, table shape and lexicon bounds. Residual: direct
authority entrances crashed on junk (lexicon_tokens/multiplier/
keyword), surrogate text rode through, batch items unjudged,
normalize/translate unbounded (text/table/value/joiner),
whitespace-only values dressed as translations at 0.9, and
duplicate normalized keys silently overwrote.
Registration: docs/DICTIONARY-CHECK-20261226.md
"""
import math


def test_text_and_batch_judgement():
    from src.common.dictionary_value import (
        dictionary_batch_or_none,
        dictionary_text_or_none,
    )
    assert dictionary_text_or_none("good") == "good"
    assert dictionary_text_or_none("good \ud800") is None
    assert dictionary_batch_or_none(["good", "bad"]) == ["good", "bad"]
    assert dictionary_batch_or_none([123, None]) is None
    assert dictionary_batch_or_none(["good \ud800"]) is None
    assert dictionary_batch_or_none("good") is None


def test_normalize_bounded_and_surrogate():
    from src.common.dictionary_value import normalize_dictionary_key
    assert normalize_dictionary_key(" Hello! ") == "hello"
    assert normalize_dictionary_key("hello \ud800") == ""
    assert normalize_dictionary_key("a " * 100000) == ""
    assert normalize_dictionary_key(["hello"]) == ""


def test_translate_bounds_and_values():
    from src.common.dictionary_value import translate_dictionary
    table = {"hello": "你好", "world": "世界"}
    assert translate_dictionary(table, "hello world", joiner=" ") == (
        "你好 世界", 0.9)
    assert translate_dictionary(
        table, "hello " * 20000, joiner=" ") is None
    assert translate_dictionary(
        {"hello": "x" * 1000000}, "hello", joiner=" ") is None
    assert translate_dictionary(
        {"hello": "   "}, "hello", joiner=" ") is None
    out = translate_dictionary(table, "hello world", joiner="x" * 100000)
    assert out == ("你好 世界", 0.9)
    out = translate_dictionary(table, "hello world", joiner="\ud800")
    assert out == ("你好 世界", 0.9)
    huge = {f"k{i}": "v" for i in range(200000)}
    huge["hello"] = "你好"
    assert translate_dictionary(huge, "hello", joiner=" ") is None


def test_translate_duplicate_normalized_first_wins():
    from src.common.dictionary_value import translate_dictionary
    assert translate_dictionary(
        {"Hello": "A", "hello!": "B"}, "hello", joiner=" ") == ("A", 0.9)


def test_lexicon_tokens_junk():
    from src.common.dictionary_value import lexicon_tokens
    assert lexicon_tokens("Not. good!") == ["not", ".", "good", "."]
    for junk in (None, 123, True, ["good"], {"good": 1}):
        assert lexicon_tokens(junk) == []
    assert lexicon_tokens("good \ud800 bad") == []
    assert lexicon_tokens("good " * 30000) == []


def test_lexicon_multiplier_junk():
    from src.common.dictionary_value import lexicon_multiplier
    words = ["very", "good"]
    assert lexicon_multiplier(words, 1, {"very": 1.5}, {}) == 1.5
    assert lexicon_multiplier(
        ["kind", "of", "good"], 2, {}, {"kind of": 0.8}) == 0.8
    for junk_words, index, inten, dimin in (
        ("verygood", 5, {"very": 2}, {}),
        ([["very"], "good"], 1, {"very": 2}, {}),
        (words, True, {"very": 2}, {}),
        (words, -1, {"very": 2}, {}),
        (words, 99, {"very": 2}, {}),
        (words, 1, None, []),
        (words, 1, {"very": float("nan")}, {}),
        (words, 1, {"very": float("inf")}, {}),
        (words, 1, {"very": "2"}, {}),
        (words, 1, {"very": True}, {}),
        (words, 1, {"very": -2}, {}),
        (words, 1, {"very": 0}, {}),
    ):
        result = lexicon_multiplier(junk_words, index, inten, dimin)
        assert result == 1.0 and math.isfinite(result)


def test_keyword_junk():
    from src.common.dictionary_value import dictionary_keyword_in_text
    assert dictionary_keyword_in_text("use", "use it")
    assert not dictionary_keyword_in_text("use", "usefulness")
    for keyword, text in (
        ("use", None), ("use", ["use"]), (["use"], "use it"),
        ("use", "use \ud800"), ("", "use"), (None, "use"),
    ):
        assert dictionary_keyword_in_text(keyword, text) is False
