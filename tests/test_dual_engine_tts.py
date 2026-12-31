"""TTS judgement sole authority is TS core (184A)."""
from __future__ import annotations

import sys
import types

import pytest

from src.common.engines import EngineUnavailableError
from src.dual_engine import tts_judgement as contract
from src.voice import tts
from src.voice.tts import split_sentences, synthesize_speech, tts_status


def test_split_sentences():
    assert split_sentences("你好。世界……再见") == [
        "你好。", "世界……", "再见"]
    assert split_sentences("没有标点") == ["没有标点"]
    assert split_sentences("。  ") == ["。"]
    assert split_sentences("") == []
    assert split_sentences("a.b!c?d;e\nf") == [
        "a.", "b!", "c?", "d;", "e", "f"]


def test_check_text_gates(monkeypatch):
    monkeypatch.setattr(tts, "MAX_TEXT_CHARS", 3)
    with pytest.raises(ValueError, match="空的"):
        tts._check_text("  ", "zf_001", [])
    with pytest.raises(ValueError, match="一次最多读 3 字（当前 4 字）"):
        tts._check_text("你好世界", "zf_001", [])
    monkeypatch.setattr(tts, "MAX_TEXT_CHARS", 2000)
    with pytest.raises(ValueError, match="没有这个中文声音：nope"):
        tts._check_text("你好", "nope", ["zf_001", "zm_009"])
    assert tts._check_text(" 你好 ", "zf_001", ["zf_001"]) == "你好"
    assert tts._check_text("你好", "anything", []) == "你好"


def test_status_and_speed_gate(monkeypatch):
    monkeypatch.setitem(sys.modules, "kokoro_onnx", None)
    monkeypatch.setitem(sys.modules, "kokoro", None)
    monkeypatch.setattr(tts, "_detect_onnx_model", lambda: None)
    status = tts_status()
    assert status["available"] is False
    assert status["engine"] is None
    assert status["voice"] == tts.DEFAULT_VOICE
    assert status["install_hint"] == tts._KOKORO_HINT
    with pytest.raises(ValueError, match="语速只能是"):
        synthesize_speech("你好", speed=3.0)
    with pytest.raises(EngineUnavailableError):
        synthesize_speech("你好", speed=1.0)


def test_status_onnx_voices_fallback(monkeypatch, tmp_path):
    monkeypatch.setitem(
        sys.modules, "kokoro_onnx", types.ModuleType("kokoro_onnx"))
    monkeypatch.setitem(sys.modules, "kokoro", None)
    detected = (tmp_path / "m.onnx", tmp_path / "v.bin", "zf_001")
    monkeypatch.setattr(tts, "_detect_onnx_model", lambda: detected)
    monkeypatch.setattr(tts, "_voices_in_file", lambda _p: [])
    status = tts_status()
    assert status["engine"] == "kokoro-onnx"
    assert status["voices_zh"] == ["zf_001"]
    assert status["install_hint"] == ""


def test_core_unavailable_fails_closed(monkeypatch):
    def _boom():
        raise RuntimeError("core down")

    monkeypatch.setattr(contract, "default_client", _boom)
    with pytest.raises(RuntimeError, match="core down"):
        split_sentences("你好。")
    with pytest.raises(RuntimeError, match="core down"):
        synthesize_speech("你好", speed=1.0)
