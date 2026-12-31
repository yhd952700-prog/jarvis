"""Voice translate judgement sole authority is TS core (180A)."""
from __future__ import annotations

import pytest

from src.common.engines import EngineUnavailableError
from src.dual_engine import voice_translate_judgement as contract
from src.voice.stt import TranscriptSegment
from src.voice.translate import translate_segments, translate_text


class _FakeProvider:
    model = "fake-1"

    def chat(self, messages):
        assert messages[0]["role"] == "system"
        assert "from auto to en" in messages[0]["content"]
        return " hello "


class MockProvider:
    model = "mock"

    def chat(self, messages):  # pragma: no cover - must not run
        raise AssertionError("mock must not chat")


def test_translate_ok_and_gates():
    result = translate_text(" 你好 ", " en ", provider=_FakeProvider())
    assert result.text == "hello"
    assert result.source_language == "auto"
    assert result.target_language == "en"
    assert result.tier == "model-gateway"
    assert result.model == "fake-1"
    with pytest.raises(ValueError, match="空"):
        translate_text("  ", "en", provider=_FakeProvider())
    with pytest.raises(ValueError, match="太长"):
        translate_text("x" * 5001, "en", provider=_FakeProvider())
    with pytest.raises(ValueError, match="目标语言"):
        translate_text("你好", " ", provider=_FakeProvider())
    with pytest.raises(EngineUnavailableError):
        translate_text("你好", "en", provider=MockProvider())


def test_translate_empty_reply_and_model_fallback():
    class _Empty:
        def chat(self, messages):
            return "  "

    with pytest.raises(EngineUnavailableError, match="没有返回译文"):
        translate_text("你好", "en", provider=_Empty())

    class _NoModel:
        def chat(self, messages):
            return "hi"

    assert translate_text("你好", "en", provider=_NoModel()).model == ""


def test_segments_preserve_timing_and_speaker():
    segments = [
        TranscriptSegment(start=0.0, end=1.0, text="你好", speaker=1),
        TranscriptSegment(start=1.0, end=2.0, text="世界"),
    ]
    out = translate_segments(segments, "en", provider=_FakeProvider())
    assert [(s.start, s.end, s.text, s.speaker) for s in out] == [
        (0.0, 1.0, "hello", 1),
        (1.0, 2.0, "hello", None),
    ]
    assert translate_segments([], "en", provider=_FakeProvider()) == ()


def test_core_unavailable_fails_closed(monkeypatch):
    def _boom():
        raise RuntimeError("core down")

    monkeypatch.setattr(contract, "default_client", _boom)
    with pytest.raises(RuntimeError):
        translate_text("你好", "en", provider=_FakeProvider())
    with pytest.raises(RuntimeError):
        translate_segments([], "en", provider=_FakeProvider())
