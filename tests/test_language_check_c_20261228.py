"""Language-check-c guards (2026-12-28): reserved/private
primary subtags, garbage defaults, regional UI language,
plugin gateway raw language input."""
import pathlib

from src.common.locale_value import (
    language_tag_or_none, language_tags_or_empty,
    stt_language_or_default, ui_language_or_default,
    ui_language_or_none)
from src.common.translate_value import (
    translate_source_or_none, translate_target_or_none)
from src.common.vision_value import language_or_default


def test_reserved_primary_refused():
    for bad in ("und", "UND", "und-Latn", "zxx", "mul",
                "mis", "non", "qaa", "qtz", "qab-CN"):
        assert language_tag_or_none(bad) is None, bad
        assert translate_target_or_none(bad) is None, bad
    assert translate_source_or_none("und") is None
    assert language_tags_or_empty(
        ["und", "zxx", "en", "qaa"]) == ["en"]
    for good in ("yue", "cmn", "tlh", "zh-Hans-CN",
                 "de-CH-1901", "es-419", "en-US"):
        assert language_tag_or_none(good) is not None, good


def test_stt_garbage_default_judged():
    assert stt_language_or_default("!!", default="x" * 5000) == "zh"
    assert stt_language_or_default(None, default="und") == "zh"
    assert stt_language_or_default("und") == "zh"
    assert stt_language_or_default("!!", default="en-US") == "en"
    assert stt_language_or_default("ja") == "ja"


def test_vision_garbage_default_judged():
    assert language_or_default("!!", default="x" * 5000) == "zh"
    assert language_or_default(None, default="und") == "zh"
    assert language_or_default("und") == "zh"
    assert language_or_default("!!", default="EN_us") == "en-US"
    assert language_or_default("zh_cn") == "zh-CN"


def test_ui_regional_language_primary():
    assert ui_language_or_none("en-US") == "en"
    assert ui_language_or_none("en_GB") == "en"
    assert ui_language_or_none("zh-Hans-CN") == "zh"
    assert ui_language_or_default("en-US") == "en"
    assert ui_language_or_none("ja") is None
    assert ui_language_or_none("und") is None
    assert ui_language_or_none("en-") is None


def test_plugin_gateway_judges_language_input():
    src = pathlib.Path(
        "src/gateway/plugins.py").read_text(encoding="utf-8")
    assert "translate_target_or_none(body.target_language)" in src
    assert "translate_source_or_none(body.source_language)" in src
    assert "body.target_language," not in src
    assert "source_language=body.source_language" not in src
