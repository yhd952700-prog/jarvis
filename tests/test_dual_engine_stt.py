"""STT judgement sole authority is TS core (185A)."""
from __future__ import annotations

import types

import pytest

from src.common.engines import EngineUnavailableError
from src.dual_engine import stt_judgement as contract
from src.voice import stt
from src.voice.stt import stt_model_name, stt_status, transcribe_audio


def test_model_name_fallback(monkeypatch):
    monkeypatch.delenv("JARVIS_STT_MODEL", raising=False)
    assert stt_model_name() == "small"
    monkeypatch.setenv("JARVIS_STT_MODEL", "  tiny ")
    assert stt_model_name() == "tiny"
    monkeypatch.setenv("JARVIS_STT_MODEL", "   ")
    assert stt_model_name() == "small"


def test_check_audio_gates(monkeypatch):
    assert stt._check_audio(b"x", "a.WAV") == ".wav"
    assert stt._check_audio(b"x", "") == ".webm"
    with pytest.raises(ValueError, match="不支持的录音格式：.txt"):
        stt._check_audio(b"x", "a.txt")
    with pytest.raises(ValueError, match="录音是空的"):
        stt._check_audio(b"", "a.wav")
    monkeypatch.setattr(stt, "MAX_AUDIO_BYTES", 3)
    with pytest.raises(ValueError, match="单条上限 25MB"):
        stt._check_audio(b"1234", "a.wav")


def test_status_and_dispatch_unavailable(monkeypatch, tmp_path):
    monkeypatch.setattr(stt, "_faster_whisper_available", lambda: False)
    monkeypatch.setattr(stt, "_whisper_cpp_binary", lambda: None)
    monkeypatch.setattr(stt, "stt_model_dir", lambda: tmp_path)
    status = stt_status()
    assert status["available"] is False
    assert status["engine"] is None
    assert status["install_hint"] == stt._FASTER_WHISPER_HINT
    assert "还没下载" in status["note"]
    with pytest.raises(EngineUnavailableError):
        transcribe_audio(b"fake", "a.wav")
    with pytest.raises(EngineUnavailableError):
        stt.transcribe_segments(b"fake", "a.wav")


def test_model_load_error_classification():
    rate = stt._model_load_error(
        RuntimeError("429 Too Many Requests"), "small")
    assert "限流" in rate.detail
    offline = stt._model_load_error(
        RuntimeError("connection timeout"), "tiny")
    assert "连不上" in offline.detail
    generic = stt._model_load_error(RuntimeError("boom"), "base")
    assert "加载失败" in generic.detail


def test_collect_segments_clamping():
    segs = [
        types.SimpleNamespace(text="  ", start=0.0, end=1.0),
        types.SimpleNamespace(text="你好", start=-1.0, end=0.5),
        types.SimpleNamespace(text="世界", start=2.0, end=1.0),
    ]
    collected = stt._collect_segments(iter(segs))
    assert [(s.start, s.end, s.text) for s in collected] == [
        (0.0, 0.5, "你好"), (2.0, 2.0, "世界")]


def test_core_unavailable_fails_closed(monkeypatch):
    def _boom():
        raise RuntimeError("core down")

    monkeypatch.setattr(contract, "default_client", _boom)
    with pytest.raises(RuntimeError, match="core down"):
        stt_model_name()
    with pytest.raises(RuntimeError, match="core down"):
        transcribe_audio(b"fake", "a.wav")
