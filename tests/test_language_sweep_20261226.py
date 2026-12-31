"""Language judgement sweep 2026-12-26: STT language via locale_value.

UI-language and language-tag judgements landed in the parallel
locale sweep (locale_value); this batch adds the STT primary-
subtag judgement to that same authority, no second authority.
"""
from src.common.locale_value import stt_language_or_default


def test_stt_language_primary_subtag_or_default():
    assert stt_language_or_default("zh") == "zh"
    assert stt_language_or_default("zh-CN") == "zh"
    assert stt_language_or_default("EN") == "en"
    assert stt_language_or_default("ja") == "ja"
    assert stt_language_or_default("yue") == "yue"
    for bad in ("", "  ", "garbage!!", "123", "english", None, 42, True):
        assert stt_language_or_default(bad) == "zh", bad


def test_stt_normalize_uses_authority():
    from src.voice.stt import _normalize_language
    assert _normalize_language("zh-CN") == "zh"
    assert _normalize_language("EN") == "en"
    assert _normalize_language("garbage!!") == "zh"
    assert _normalize_language("") == "zh"
