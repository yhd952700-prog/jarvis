"""Diarization judgement sole authority is TS core (182A)."""
from __future__ import annotations

import sys
import types

import pytest

from src.common.engines import EngineUnavailableError
from src.dual_engine import diarization_judgement as contract
from src.voice import diarization
from src.voice.diarization import (
    SpeakerTurn,
    assign_speakers,
    diarization_status,
    diarize_audio,
)
from src.voice.stt import TranscriptSegment


def test_status_and_gates(monkeypatch, tmp_path):
    # engine 只报引擎装没装（sherpa-onnx 是随包运行期依赖，CI 里
    # 在位），与模型文件无关；available 才要求引擎+双模型齐。
    # 显式控制引擎在/不在，钉满真值表，不依赖跑测环境装没装包。
    monkeypatch.setenv(
        "JARVIS_DIARIZATION_SEGMENTATION_MODEL", str(tmp_path / "nope.onnx"))
    monkeypatch.setenv(
        "JARVIS_DIARIZATION_EMBEDDING_MODEL", str(tmp_path / "nope2.onnx"))
    monkeypatch.setitem(sys.modules, "sherpa_onnx", None)
    status = diarization_status()
    assert status["available"] is False
    assert status["engine"] is None
    assert status["segmentation_model_ready"] is False
    assert status["embedding_model_ready"] is False
    assert "说话人分离模型还没放好" in status["install_hint"]
    fake_engine = types.ModuleType("sherpa_onnx")
    fake_engine.OfflineSpeakerDiarization = object
    monkeypatch.setitem(sys.modules, "sherpa_onnx", fake_engine)
    status = diarization_status()
    assert status["available"] is False
    assert status["engine"] == "sherpa-onnx"
    assert status["segmentation_model_ready"] is False
    assert status["embedding_model_ready"] is False
    assert "说话人分离模型还没放好" in status["install_hint"]
    with pytest.raises(EngineUnavailableError):
        diarize_audio(b"RIFF....fake-wav-bytes")
    with pytest.raises(ValueError, match="空"):
        diarize_audio(b"")
    with pytest.raises(ValueError, match="说话人数"):
        diarize_audio(b"x", num_speakers=0)
    with pytest.raises(ValueError, match="说话人数"):
        diarize_audio(b"x", num_speakers=-2)
    monkeypatch.setattr(diarization, "MAX_AUDIO_BYTES", 4)
    with pytest.raises(ValueError, match="太大"):
        diarize_audio(b"12345")
    seg = tmp_path / "seg.onnx"
    seg.write_bytes(b"x")
    emb = tmp_path / "emb.onnx"
    emb.write_bytes(b"y")
    monkeypatch.setenv("JARVIS_DIARIZATION_SEGMENTATION_MODEL", str(seg))
    monkeypatch.setenv("JARVIS_DIARIZATION_EMBEDDING_MODEL", str(emb))
    status = diarization_status()
    assert status["available"] is True
    assert status["engine"] == "sherpa-onnx"
    assert status["segmentation_model_ready"] is True
    assert status["embedding_model_ready"] is True
    assert status["install_hint"] == ""
    monkeypatch.setitem(sys.modules, "sherpa_onnx", None)
    status = diarization_status()
    assert status["available"] is False
    assert status["engine"] is None
    assert status["segmentation_model_ready"] is True
    assert status["embedding_model_ready"] is True


def test_model_path_env_and_default(monkeypatch, tmp_path):
    model = tmp_path / "seg.onnx"
    model.write_bytes(b"x")
    monkeypatch.setenv("JARVIS_DIARIZATION_SEGMENTATION_MODEL", str(model))
    assert diarization.segmentation_model_path() == model
    empty = tmp_path / "empty.onnx"
    empty.write_bytes(b"")
    monkeypatch.setenv("JARVIS_DIARIZATION_SEGMENTATION_MODEL", str(empty))
    assert diarization.segmentation_model_path() is None
    monkeypatch.delenv("JARVIS_DIARIZATION_SEGMENTATION_MODEL")
    monkeypatch.setattr(diarization, "data_dir", lambda: tmp_path)
    assert diarization.segmentation_model_path() is None
    default = tmp_path / "voice" / "models" / "diarization-segmentation.onnx"
    default.parent.mkdir(parents=True)
    default.write_bytes(b"y")
    assert diarization.segmentation_model_path() == default


def test_assign_speakers_overlap_tie_and_unknown():
    segments = (
        TranscriptSegment(start=0.0, end=1.5, text="你好"),
        TranscriptSegment(start=1.5, end=3.25, text="Hello"),
        TranscriptSegment(start=4.0, end=5.0, text="未分离"),
    )
    turns = (
        SpeakerTurn(start=0.0, end=1.6, speaker=0),
        SpeakerTurn(start=1.6, end=3.5, speaker=1),
        SpeakerTurn(start=1.6, end=3.5, speaker=2),
    )
    assigned = assign_speakers(segments, turns)
    assert [s.speaker for s in assigned] == [0, 1, None]
    assert [s.text for s in assigned] == ["你好", "Hello", "未分离"]
    assert assign_speakers(None, turns) == ()
    assert assign_speakers(segments, None)[0].speaker is None


def test_core_unavailable_fails_closed(monkeypatch):
    def _boom():
        raise RuntimeError("core down")

    monkeypatch.setattr(contract, "default_client", _boom)
    with pytest.raises(RuntimeError):
        diarization_status()
    with pytest.raises(RuntimeError):
        diarize_audio(b"x")
    with pytest.raises(RuntimeError):
        assign_speakers(
            [TranscriptSegment(start=0.0, end=1.0, text="x")],
            [SpeakerTurn(start=0.0, end=1.0, speaker=0)],
        )
