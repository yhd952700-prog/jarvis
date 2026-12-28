"""language-check 2026-12-28: local language copies delegate."""
import pytest
from src.common.plugin_value import translate_result_or_none
from src.common.translate_value import translate_source_or_none
from src.common.vision_value import language_or_default
from src.common.voice_shape_value import language_input_or_raise


class _Evil(str):
    def strip(self, *a):
        raise RuntimeError("hook")
    def lower(self):
        raise RuntimeError("hook")


def test_vision_language_delegates_tag_authority():
    assert language_or_default(_Evil("en")) == "zh"
    assert language_or_default("ｅｎ") == "en"
    assert language_or_default("zh_CN") == "zh-CN"
    assert language_or_default("zh-Hans-CN") == "zh-Hans-CN"
    assert language_or_default("banana!!") == "zh"


def test_translate_source_auto_exact_fullwidth():
    assert translate_source_or_none(_Evil("auto")) is None
    assert translate_source_or_none("ａｕｔｏ") == "auto"
    assert translate_source_or_none(" AUTO ") == "auto"


def test_voice_language_input_judged():
    assert language_input_or_raise(None) == "zh"
    assert language_input_or_raise("") == "zh"
    assert language_input_or_raise("ｅｎ") == "en"
    assert language_input_or_raise("zh_CN") == "zh-CN"
    with pytest.raises(ValueError):
        language_input_or_raise("banana!!")


def test_plugin_translate_result_languages_normalized():
    class R:
        source_text = "hi"; translated_text = "x"
        source_language = "ZH_cn"; target_language = "ｅｎ"
        confidence = 0.9; from_cache = False
    out = translate_result_or_none(R())
    assert out["source_language"] == "zh-CN"
    assert out["target_language"] == "en"
    R.target_language = "auto"
    assert translate_result_or_none(R()) is None
    R.target_language = "en"; R.source_language = "auto"
    assert translate_result_or_none(R())["source_language"] == "auto"
