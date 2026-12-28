"""translate-check-c 2026-12-28 residual guard."""
from src.common.translate_value import (
    supported_translate_language_or_none,
    translate_cache_size_or_default,
    translate_text_or_none,
    translated_text_or_none,
)


class EvilStr(str):
    def strip(self, *a, **k):
        raise RuntimeError("hook strip")

    def encode(self, *a, **k):
        raise RuntimeError("hook encode")


class EvilInt(int):
    def __le__(self, other):
        raise RuntimeError("hook le")

    def __ge__(self, other):
        raise RuntimeError("hook ge")


def test_evil_hooks_do_not_crash_or_ride():
    assert translate_text_or_none(EvilStr("hello")) == "hello"
    assert type(translate_text_or_none(EvilStr("hello"))) is str
    assert translated_text_or_none(EvilStr("hello")) == "hello"
    assert translate_cache_size_or_default(EvilInt(5)) == 1000


def test_cache_default_bounded():
    assert translate_cache_size_or_default("x", default=10**9) == 1000
    assert translate_cache_size_or_default("x", default=-5) == 1000
    assert translate_cache_size_or_default("x", default=True) == 1000
    assert translate_cache_size_or_default("x", default=50) == 50


def test_supported_shape_bounded():
    assert supported_translate_language_or_none("en", None) is None
    assert supported_translate_language_or_none("en", "en") is None
    assert supported_translate_language_or_none(
        "en", [EvilStr("en")]) == "en"
    assert supported_translate_language_or_none(
        "en", ["x"] * 100000) is None
    assert supported_translate_language_or_none(
        "en", [123, None, "en"]) == "en"


def test_zh_script_resolution():
    codes = ["zh-CN", "zh-TW"]
    assert supported_translate_language_or_none("zh-Hant", codes) == "zh-TW"
    assert supported_translate_language_or_none("zh-Hans", codes) == "zh-CN"
    assert supported_translate_language_or_none(
        "zh-Hant-CN", codes) == "zh-TW"
    assert supported_translate_language_or_none(
        "zh-Hans-TW", codes) == "zh-CN"
    assert supported_translate_language_or_none("zh-HK", codes) == "zh-TW"
    assert supported_translate_language_or_none("zh", codes) == "zh-CN"


def test_translated_bidi_refused_zwj_kept():
    assert translated_text_or_none("hi\u202eevil") is None
    assert translated_text_or_none("hi\u2066evil") is None
    assert translated_text_or_none("a\u200db") == "a\u200db"
    assert translated_text_or_none("line1\nline2") == "line1\nline2"


def test_argos_zh_script_not_same_language():
    from src.ai.tools.oss_tools import translate_argos

    result = translate_argos("你好", "zh-CN", "zh-TW")
    assert "相同" not in str(result)
    same = translate_argos("你好", "zh-CN", "zh-CN")
    assert "相同" in str(same)
