"""Translate judgement sweep 2026-12-26: red-first regression tests.

Defects: target "auto" reached the translation prompt / simultaneous
chain (auto is source-only); the dictionary plugin rejected
"ZH_cn"/"EN"/"en-US" verbatim, accepted garbage source languages,
returned "[target] text" as a fake translation for unsupported
pairs / unknown source at 0.8-0.9 confidence, echoed junk target
on empty text, crashed on non-str text and junk cache_size, and
batch_translate iterated a bare string character by character.
Registration: docs/TRANSLATE-SWEEP-20261226.md
"""
import pytest


class _FakeProvider:
    model = "fake-1"

    def chat(self, messages):
        self.messages = messages
        return "hello"


def test_translate_target_auto_refused_source_auto_normalized():
    from src.voice.translate import translate_text
    for junk in ("auto", "AUTO", " auto "):
        with pytest.raises(ValueError):
            translate_text("你好", junk, provider=_FakeProvider())
    result = translate_text("你好", "en", source_language=" AUTO ",
                            provider=_FakeProvider())
    assert result.source_language == "auto"


def test_simultaneous_target_auto_refused():
    from src.ai.simultaneous import SentenceInterpreter, SimultaneousError
    with pytest.raises(SimultaneousError):
        SentenceInterpreter(target_language="auto",
                            translate=lambda s, t: "x")


def _plugin():
    from plugins.translate.translate_plugin import TranslatePlugin
    plugin = TranslatePlugin()
    assert plugin.initialize() is True
    assert plugin.activate() is True
    return plugin


def test_plugin_language_normalized_to_supported():
    plugin = _plugin()
    result = plugin.translate_text("hello", "ZH_cn", source_language="EN")
    assert result.target_language == "zh-CN"
    assert result.source_language == "en"
    assert result.translated_text == "你好"
    result = plugin.translate_text("hello", "ja-JP", source_language="en-US")
    assert result.target_language == "ja"
    assert result.source_language == "en"
    result = plugin.translate_text("hello", "zh", source_language="en")
    assert result.target_language == "zh-CN"
    result = plugin.translate_text("你好", "en", source_language="zh-HK")
    assert result.source_language == "zh-TW"


def test_plugin_garbage_source_and_unsupported_pair_honest():
    plugin = _plugin()
    with pytest.raises(ValueError):
        plugin.translate_text("hello", "zh-CN",
                              source_language="garbage!!")
    with pytest.raises(ValueError):
        plugin.translate_text("hello", "zh-CN", source_language="xx")
    # Supported languages, no dictionary pair: never "[de] hello".
    with pytest.raises(ValueError):
        plugin.translate_text("bonjour", "de", source_language="fr")
    # Unknown detected source: never a fake translation.
    with pytest.raises(ValueError):
        plugin.translate_text("zxqw vbtp", "zh-CN")


def test_plugin_empty_text_still_validates_target():
    plugin = _plugin()
    with pytest.raises(ValueError):
        plugin.translate_text("   ", "garbage!!")
    result = plugin.translate_text("   ", "ZH_cn")
    assert result.target_language == "zh-CN"


def test_plugin_non_str_and_oversize_text_refused():
    plugin = _plugin()
    for junk in (123, None, True, ["hello"]):
        with pytest.raises(ValueError):
            plugin.translate_text(junk, "zh-CN", source_language="en")
    with pytest.raises(ValueError):
        plugin.translate_text("x" * 5001, "zh-CN", source_language="en")
    assert plugin.detect_language(None).detected_language == "unknown"
    assert plugin.detect_language(123).confidence == 0.0


def test_plugin_cache_size_junk_keeps_default_bounded():
    from plugins.translate.translate_plugin import TranslatePlugin
    for junk in ("big", -5, 0, True, float("nan"), 10 ** 9):
        plugin = TranslatePlugin()
        assert plugin.initialize({"cache_size": junk}) is True
        assert plugin.activate() is True
        result = plugin.translate_text("hello", "zh-CN",
                                       source_language="en")
        assert result.translated_text == "你好"
        assert plugin.get_cache_stats()["max_size"] <= 10000
        assert plugin.get_cache_stats()["max_size"] >= 1


def test_plugin_batch_rejects_bare_string_and_oversize():
    plugin = _plugin()
    with pytest.raises(ValueError):
        plugin.batch_translate("hello", "zh-CN", source_language="en")
    with pytest.raises(ValueError):
        plugin.batch_translate(["hello"] * 101, "zh-CN",
                               source_language="en")
    results = plugin.batch_translate(["hello", "thanks"], "zh-CN",
                                     source_language="en")
    assert [r.translated_text for r in results] == ["你好", "谢谢"]
