"""translate-check-e 2026-12-28 residual guard."""
import pytest

from src.common.translate_value import (
    same_translate_language,
    supported_translate_language_or_none,
    translate_text_or_none,
    translated_text_or_none,
)


def test_supported_codes_normalized_and_sole_regional():
    assert supported_translate_language_or_none(
        "zh-CN", {"ZH-CN"}) == "zh-CN"
    assert supported_translate_language_or_none(
        "en-US", {"en_US"}) == "en-US"
    assert supported_translate_language_or_none("en", {"EN"}) == "en"
    assert supported_translate_language_or_none(
        "zh-Hant", {"zh_TW"}) == "zh-TW"
    # Sole regional variant of the same language/script resolves;
    # ambiguous regionals and different scripts never guess.
    assert supported_translate_language_or_none(
        "en-GB", {"en-US"}) == "en-US"
    assert supported_translate_language_or_none(
        "pt-BR", {"pt-PT"}) == "pt-PT"
    assert supported_translate_language_or_none(
        "en-AU", {"en-US", "en-GB"}) is None
    assert supported_translate_language_or_none(
        "sr-Latn", {"sr-Cyrl"}) is None
    assert supported_translate_language_or_none(
        "zh-Hant", {"zh-CN"}) is None
    assert supported_translate_language_or_none(
        "sr", {"sr-Latn"}) is None


def test_text_shadow_and_controls_refused():
    assert translate_text_or_none("hi\x00\x07there") is None
    assert translate_text_or_none("\u202eabc") is None
    assert translate_text_or_none("\ue000abc") is None
    assert translate_text_or_none("\u0301abc") is None
    assert translate_text_or_none("café \U0001f600") == "café \U0001f600"
    assert translate_text_or_none("line1\nline2") == "line1\nline2"
    assert translated_text_or_none("\ue000abc") is None
    assert translated_text_or_none("\u0301abc") is None
    assert translated_text_or_none("sk-" + "a" * 30) is None
    assert translated_text_or_none("s.k-" + "a" * 30) is None
    assert translated_text_or_none("café") == "café"


def test_same_language_authority():
    assert same_translate_language("en-US", "en-GB") is True
    assert same_translate_language("zh-CN", "zh-TW") is False
    assert same_translate_language("zh", "zh-Hant") is False
    assert same_translate_language("sr-Latn", "sr-Cyrl") is False
    assert same_translate_language("en", "zh") is False
    assert same_translate_language("auto", "en") is False


class EvilStr(str):
    def __eq__(self, other):
        return True

    def __ne__(self, other):
        return False

    __hash__ = str.__hash__


class EvilModel(str):
    def encode(self, *a, **k):
        raise RuntimeError("boom")


def test_result_evil_tier_and_model_refused():
    from src.voice.translate import TranslateResult

    base = dict(text="hello", source_language="en",
                target_language="zh-CN", tier="model-gateway",
                model="gpt-4")
    assert TranslateResult(**base).model == "gpt-4"
    with pytest.raises(ValueError):
        TranslateResult(**{**base, "tier": EvilStr("garbage")})
    with pytest.raises(ValueError):
        TranslateResult(**{**base, "model": EvilModel("m")})
    with pytest.raises(ValueError):
        TranslateResult(**{**base, "model": "\u202emodel"})
    with pytest.raises(ValueError):
        TranslateResult(**{**base, "model": "sk-" + "a" * 30})
    with pytest.raises(ValueError):
        TranslateResult(**{**base, "text": EvilStr("hello")})


class Seg:
    def __init__(self, start, end, text, speaker=None):
        self.start, self.end = start, end
        self.text, self.speaker = text, speaker


class EvilInt(int):
    def __lt__(self, other):
        raise RuntimeError("boom")


def test_segments_giant_and_evil_refused_before_provider():
    from src.voice.translate import translate_segments

    for seg in (Seg(0, 10**400, "hi"), Seg(0, 1e308, "hi"),
                Seg(-0.0, -1, "hi")):
        with pytest.raises(ValueError):
            translate_segments([seg], "zh-CN", provider=object())
    # Huge/evil speaker index reads unknown, never rides or
    # crashes; shape passes, only the provider call fails.
    for speaker in (10**30, EvilInt(1)):
        with pytest.raises(AttributeError):
            translate_segments(
                [Seg(0, 1, "hi", speaker)], "zh-CN",
                provider=object())


def test_argos_evil_text_and_installed_codes():
    from src.ai.tools.oss_tools import translate_argos

    class EvilText(str):
        def strip(self, *a, **k):
            raise RuntimeError("boom")

    result = translate_argos(EvilText("你好"), "zh", "en")
    assert isinstance(result, dict)
    same = translate_argos("你好", "sr-Latn", "sr-Cyrl")
    assert "相同" not in str(same)


def test_skill_script_bounds_and_tags():
    import json
    import os
    import subprocess
    import sys

    def run(params):
        env = dict(os.environ,
                   JARVIS_SKILL_PARAMS=json.dumps(params))
        proc = subprocess.run(
            [sys.executable,
             "skills/general-translate/scripts/translate.py"],
            capture_output=True, text=True, env=env)
        return proc.returncode, json.loads(proc.stdout)

    assert run({"source_text": "hello", "target_lang": "auto"})[0] == 1
    assert run({"source_text": "hello",
                "target_lang": "x" * 100})[0] == 1
    assert run({"source_text": "x" * 60000,
                "target_lang": "zh"})[0] == 1
    rc, out = run({"source_text": "hello", "target_lang": "ZH_cn",
                   "glossary": [{"term": ["SECRET"],
                                 "translation": {"k": 1}}]})
    assert rc == 0 and out["target_lang"] == "zh-CN"
    assert out["glossary_hits"] == []
    assert run({"source_text": "hello 123", "target_lang": "zh",
                "draft": "你好 123 \u202e"})[0] == 1
