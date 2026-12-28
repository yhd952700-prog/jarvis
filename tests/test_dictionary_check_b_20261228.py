"""Dictionary-check-b 2026-12-28 residual shapes.

Shadow/secret text rode dictionary entrances and out as
translations, fullwidth keys were a second identity beside
the bare one, lexicon tokens dropped fullwidth words and
split accented ones, negation crossed semicolons, evil
containers crashed batch/multiplier, multiplier lookup
missed case/fullwidth spellings, and keyword match missed
NBSP/fullwidth text. Registration:
docs/DICTIONARY-CHECK-B-20261228.md
"""
SECRET = "sk-" + "A" * 32


def test_shadow_secret_control_refused():
    from src.common.dictionary_value import (
        dictionary_batch_or_none, dictionary_text_or_none,
        translate_dictionary)
    for junk in ("good\ue000", "good\u202e", "\u0301good",
                 "good\x00bad", SECRET, "s.k-" + "A" * 32):
        assert dictionary_text_or_none(junk) is None, repr(junk)
    assert dictionary_text_or_none("café 中文 🚀") == "café 中文 🚀"
    assert dictionary_text_or_none("") == ""
    assert dictionary_batch_or_none(["good", SECRET]) is None
    table = {"hello": "你好", "world": "世界"}
    assert translate_dictionary(
        {"hello": SECRET}, "hello", joiner=" ") is None
    assert translate_dictionary(
        {"hello": "你好\u202e"}, "hello", joiner=" ") is None
    assert translate_dictionary(
        table, "hello " + SECRET, joiner=" ") is None
    out = translate_dictionary(table, "hello world", joiner=SECRET[:16])
    assert out == ("你好 世界", 0.9)


def test_normalize_folds_fullwidth_refuses_shadow():
    from src.common.dictionary_value import (
        normalize_dictionary_key, translate_dictionary)
    assert normalize_dictionary_key("ｈｅｌｌｏ") == "hello"
    assert normalize_dictionary_key("hello\u00a0world") == "hello world"
    assert normalize_dictionary_key("café") == "café"
    assert normalize_dictionary_key("sí") != normalize_dictionary_key("si")
    for junk in ("hell\u043e", "hel\u200blo", "hello\ue000", SECRET):
        assert normalize_dictionary_key(junk) == "", repr(junk)
    table = {"hello": "A", "ｈｅｌｌｏ": "B"}
    assert translate_dictionary(table, "ｈｅｌｌｏ", joiner=" ") == ("A", 0.9)


def test_lexicon_tokens_fold_and_boundaries():
    from src.common.dictionary_value import lexicon_tokens
    assert lexicon_tokens("ｇｏｏｄ") == ["good"]
    assert lexicon_tokens("don’t café naïve") == ["don't", "café", "naïve"]
    assert lexicon_tokens("not; good") == ["not", ".", "good"]
    assert lexicon_tokens("not: good") == ["not", ".", "good"]
    assert lexicon_tokens("not\ngood") == ["not", ".", "good"]
    assert lexicon_tokens("good\ue000 bad") == []


def test_evil_containers_exact():
    from src.common.dictionary_value import (
        dictionary_batch_or_none, lexicon_multiplier)

    class EvilList(list):
        def __len__(self):
            raise RuntimeError("len")

        def __iter__(self):
            raise RuntimeError("iter")

    class EvilInt(int):
        pass

    class EvilFloat(float):
        pass

    assert dictionary_batch_or_none(EvilList(["good"])) is None
    assert lexicon_multiplier(
        EvilList(["very", "good"]), 1, {"very": 1.5}, {}) == 1.0
    assert lexicon_multiplier(
        ["very", "good"], EvilInt(1), {"very": 1.5}, {}) == 1.0
    assert lexicon_multiplier(
        ["very", "good"], 1, {"very": EvilFloat(1.5)}, {}) == 1.0
    assert lexicon_multiplier(
        ["very", "good"], 1, {"very": 10 ** 400}, {}) == 1.0
    assert dictionary_batch_or_none(("good", "bad")) == ["good", "bad"]


def test_multiplier_spelling_fold():
    from src.common.dictionary_value import lexicon_multiplier
    assert lexicon_multiplier(["Very", "good"], 1, {"very": 1.5}, {}) == 1.5
    assert lexicon_multiplier(
        ["very", "good"], 1, {"ｖｅｒｙ": 1.5}, {}) == 1.5
    assert lexicon_multiplier(
        ["kind", "of", "good"], 2, {}, {"kind  of": 0.5}) == 0.5
    assert lexicon_multiplier(
        ["kind", "of", "good"], 2, {}, {"Kind Of": 0.5}) == 0.5


def test_keyword_fold_and_unicode_boundary():
    from src.common.dictionary_value import dictionary_keyword_in_text
    assert dictionary_keyword_in_text("hello world", "hello\u00a0world")
    assert dictionary_keyword_in_text("use", "ｕｓｅ it")
    assert dictionary_keyword_in_text("café", "un café svp")
    assert not dictionary_keyword_in_text("café", "xcafé")
    assert not dictionary_keyword_in_text("café", "caféx")
    assert not dictionary_keyword_in_text("use", "use\ue000 it")
    assert not dictionary_keyword_in_text("use", "usefulness")
