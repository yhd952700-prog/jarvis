"""VAD judgement sole authority is TS core (186A)."""
from __future__ import annotations

from pathlib import Path

import pytest

from src.dual_engine import vad_judgement as contract
from src.voice import vad
from src.voice.vad import (
    RmsVad,
    create_speech_detector,
    vad_model_path,
    vad_status,
)


def test_model_path_env_and_default(monkeypatch, tmp_path):
    monkeypatch.setenv("JARVIS_VAD_MODEL_PATH", "  /tmp/custom.onnx ")
    assert vad_model_path() == Path("/tmp/custom.onnx")
    monkeypatch.setenv("JARVIS_VAD_MODEL_PATH", "   ")
    monkeypatch.setattr(vad, "data_dir", lambda: tmp_path)
    assert vad_model_path() == (
        tmp_path / "voice" / "vad" / "silero_vad.onnx")


def test_status_three_tiers(monkeypatch, tmp_path):
    model = tmp_path / "silero_vad.onnx"
    monkeypatch.setattr(vad, "vad_model_path", lambda: model)
    monkeypatch.setattr(vad, "_engine_present", lambda: False)
    status = vad_status()
    assert status["tier"] == "engine_missing"
    assert status["available"] is False
    assert status["engine"] == "rms_fallback"
    monkeypatch.setattr(vad, "_engine_present", lambda: True)
    status = vad_status()
    assert status["tier"] == "model_missing"
    assert str(model) in status["detail"]
    model.write_bytes(b"x")
    status = vad_status()
    assert status["tier"] == "available"
    assert status["available"] is True
    assert status["engine"] == "sherpa-onnx-silero"


def test_rms_speech_threshold(monkeypatch):
    detector = RmsVad()
    assert detector.is_speech([0.0] * 160) is False
    assert detector.is_speech([0.5] * 160) is True
    assert detector.is_speech([]) is False
    monkeypatch.setattr(vad, "SILENCE_RMS", 0.6)
    assert detector.is_speech([0.5] * 160) is False


def test_factory_fallback(monkeypatch):
    monkeypatch.setattr(
        vad, "vad_status", lambda: {"tier": "model_missing"})
    assert isinstance(create_speech_detector(), RmsVad)
    monkeypatch.setattr(
        vad, "vad_status", lambda: {"tier": "available"})

    def _boom(sample_rate=16000):
        raise RuntimeError("model broken")

    monkeypatch.setattr(vad, "SherpaSileroVad", _boom)
    assert isinstance(create_speech_detector(), RmsVad)


def test_core_unavailable_fails_closed(monkeypatch):
    def _boom():
        raise RuntimeError("core down")

    monkeypatch.setattr(contract, "default_client", _boom)
    with pytest.raises(RuntimeError, match="core down"):
        vad_status()
    with pytest.raises(RuntimeError, match="core down"):
        RmsVad().is_speech([0.5] * 160)
    with pytest.raises(RuntimeError, match="core down"):
        create_speech_detector()
