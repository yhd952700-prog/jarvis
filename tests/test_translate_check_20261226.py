"""Translate check 2026-12-26 residual shapes, red-first.

Registration: docs/TRANSLATE-CHECK-20261226.md
"""
import pytest


class _Provider:
    model = "fake-1"

    def __init__(self, reply="hello"):
        self.reply = reply
        self.calls = 0

    def chat(self, messages):
        self.calls += 1
        self.messages = messages
        return self.reply


def test_voice_text_only_true_text_no_repr_into_prompt():
    from src.voice.translate import translate_text
    for junk in (["SECRET"], {"token": "SECRET"}, 123, True, b"hi",
                 "hi\ud800"):
        provider = _Provider()
        with pytest.raises(ValueError):
            translate_text(junk, "en", provider=provider)
        assert provider.calls == 0


def test_voice_provider_reply_and_model_only_true_text():
    from src.common.engines import EngineUnavailableError
    from src.voice.translate import translate_text
    for junk in ({"token": "SECRET"}, ["SECRET"], 123, "hi\ud800",
                 "x" * 50001):
        with pytest.raises(EngineUnavailableError):
            translate_text("你好", "en", provider=_Provider(junk))

    class JunkModel(_Provider):
        model = {"token": "SECRET"}

    result = translate_text("你好", "en", provider=JunkModel())
    assert result.model == "" and "SECRET" not in result.text


def test_translate_result_direct_construct_judged():
    from src.voice.translate import TranslateResult
    ok = TranslateResult("hello", "auto", "en", "model-gateway", "m")
    assert ok.text == "hello"
    for args in ((["SECRET"], "auto", "en", "model-gateway", "m"),
                 ("hello", 123, "en", "model-gateway", "m"),
                 ("hello", "auto", "auto", "model-gateway", "m"),
                 ("hello", "auto", "en", [], "m"),
                 ("hello", "auto", "en", "model-gateway", {}),
                 ("", "auto", "en", "model-gateway", "m")):
        with pytest.raises(ValueError):
            TranslateResult(*args)


def test_translate_segments_shape_judged_no_bare_string():
    from src.voice.stt import TranscriptSegment
    from src.voice.translate import translate_segments
    provider = _Provider()
    for junk in ("abc", {"text": "hi"}, 123,
                 [TranscriptSegment(0.0, 1.0, ["SECRET"])],
                 [TranscriptSegment("x", 1.0, "hi")],
                 [TranscriptSegment(2.0, 1.0, "hi")],
                 [TranscriptSegment(0.0, float("nan"), "hi")]):
        with pytest.raises(ValueError):
            translate_segments(junk, "en", provider=provider)
    assert provider.calls == 0
    # Garbage speaker reads honest unknown, timing/text preserved.
    out = translate_segments(
        [TranscriptSegment(0.0, 1.0, "你好", speaker={"t": 1})],
        "en", provider=_Provider())
    assert out[0].speaker is None and out[0].text == "hello"
    with pytest.raises(ValueError):
        translate_segments(
            [TranscriptSegment(0.0, 1.0, "你好")] * 1001,
            "en", provider=_Provider())


def test_argos_codes_normalized_same_language_and_surrogate_refused():
    from src.ai.tools.oss_tools import translate_argos
    # Uppercase / region forms are valid codes (unavailable here is
    # honest: Argos not installed), never "code invalid".
    for frm, to in (("ZH", "EN"), ("zh-CN", "en-US"), ("zh_cn", "en")):
        out = translate_argos("hi", frm, to)
        assert out["status"] == "unavailable", out
    for frm, to in (("zh", "zh"), ("zh-CN", "zh"), ("auto", "en"),
                    ("zh", "auto"), (["zh"], "en")):
        out = translate_argos("hi", frm, to)
        assert out["success"] is False and out["status"] == "failed", out
    out = translate_argos("hi\ud800", "zh", "en")
    assert out["status"] == "failed"


def test_dictionary_table_values_only_true_text():
    from src.common.dictionary_value import translate_dictionary
    assert translate_dictionary(
        {"a": {"token": "SECRET"}}, "a", joiner=" ") is None
    assert translate_dictionary({"a": 123}, "a", joiner=" ") is None
    assert translate_dictionary([("a", "b")], "a", joiner=" ") is None
    assert translate_dictionary(
        {"a": "b", "c": {"token": "SECRET"}}, "a", joiner=" ") == ("b", 0.9)
    assert translate_dictionary(
        {"a": "b"}, "a", joiner={"token": "SECRET"}) == ("b", 0.9)


def test_plugin_translate_request_bounded():
    from pydantic import ValidationError
    from src.gateway.plugins import TranslateRequest
    with pytest.raises(ValidationError):
        TranslateRequest(text="x" * 5001, target_language="en")
    with pytest.raises(ValidationError):
        TranslateRequest(text="hi", target_language="e" * 51)
    with pytest.raises(ValidationError):
        TranslateRequest(text="hi", target_language="en",
                         source_language="e" * 51)
