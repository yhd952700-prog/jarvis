"""语音深化验证（后端建议 D 分片 A）。

口径：模型/引擎缺失诚实不可用（503 语义的 EngineUnavailableError），
绝不编分离/译文；字幕段 SRT/VTT 由 pysubs2 生成且能被 pysubs2
读回对齐；翻译只走模型网关档，mock 不产译文。
"""

from __future__ import annotations

import pytest

from src.common.engines import EngineUnavailableError
from src.voice.diarization import (
    SpeakerTurn,
    assign_speakers,
    diarization_status,
    diarize_audio,
)
from src.voice.stt import TranscriptSegment, transcribe_segments
from src.voice.subtitles import segments_to_srt, segments_to_vtt
from src.voice.translate import translate_segments, translate_text

SEGMENTS = (
    TranscriptSegment(start=0.0, end=1.5, text="你好", speaker=0),
    TranscriptSegment(start=1.5, end=3.25, text="Hello there", speaker=1),
    TranscriptSegment(start=4.0, end=5.0, text="未分离段"),
)


def test_srt_vtt_roundtrip_via_pysubs2():
    import pysubs2

    srt = segments_to_srt(SEGMENTS)
    assert "00:00:00,000 --> 00:00:01,500" in srt
    assert "[说话人1] 你好" in srt
    assert "[说话人2] Hello there" in srt
    assert "未分离段" in srt and "[说话人3]" not in srt
    parsed = pysubs2.SSAFile.from_string(srt, format_="srt")
    assert len(parsed) == 3
    assert parsed[1].start == 1500 and parsed[1].end == 3250

    vtt = segments_to_vtt(SEGMENTS)
    assert vtt.startswith("WEBVTT")
    assert "00:00:01.500 --> 00:00:03.250" in vtt
    parsed_vtt = pysubs2.SSAFile.from_string(vtt, format_="vtt")
    assert len(parsed_vtt) == 3


def test_subtitles_reject_bad_times():
    with pytest.raises(ValueError):
        segments_to_srt([TranscriptSegment(start=2.0, end=1.0, text="x")])


def test_diarization_missing_models_honest_unavailable(monkeypatch, tmp_path):
    monkeypatch.setenv(
        "JARVIS_DIARIZATION_SEGMENTATION_MODEL", str(tmp_path / "nope.onnx")
    )
    monkeypatch.setenv(
        "JARVIS_DIARIZATION_EMBEDDING_MODEL", str(tmp_path / "nope2.onnx")
    )
    status = diarization_status()
    assert status["available"] is False
    assert status["segmentation_model_ready"] is False
    assert status["install_hint"]
    with pytest.raises(EngineUnavailableError):
        diarize_audio(b"RIFF....fake-wav-bytes")
    with pytest.raises(ValueError):
        diarize_audio(b"")
    with pytest.raises(ValueError):
        diarize_audio(b"x", num_speakers=0)


def test_assign_speakers_overlap_and_unknown():
    turns = (
        SpeakerTurn(start=0.0, end=1.6, speaker=0),
        SpeakerTurn(start=1.6, end=3.5, speaker=1),
    )
    assigned = assign_speakers(SEGMENTS, turns)
    assert [s.speaker for s in assigned] == [0, 1, None]


def test_transcribe_segments_requires_faster_whisper(monkeypatch):
    import src.voice.stt as stt

    monkeypatch.setattr(stt, "_faster_whisper_available", lambda: False)
    with pytest.raises(EngineUnavailableError):
        transcribe_segments(b"fake", "a.wav")
    with pytest.raises(ValueError):
        transcribe_segments(b"", "a.wav")


class _FakeProvider:
    model = "fake-real-model"

    def chat(self, messages):
        assert messages[0]["role"] == "system"
        return "translated:" + messages[1]["content"]


class MockProvider:
    model = "mock-model"

    def chat(self, messages):  # pragma: no cover - 不应被调用
        raise AssertionError("mock provider must not produce translations")


def test_translate_via_model_gateway_tier():
    result = translate_text("你好", "en", provider=_FakeProvider())
    assert result.text == "translated:你好"
    assert result.tier == "model-gateway"
    assert result.model == "fake-real-model"


def test_translate_mock_or_unconfigured_honest_unavailable():
    with pytest.raises(EngineUnavailableError):
        translate_text("你好", "en", provider=MockProvider())
    with pytest.raises(ValueError):
        translate_text("  ", "en", provider=_FakeProvider())
    with pytest.raises(ValueError):
        translate_text("你好", "", provider=_FakeProvider())


def test_translate_segments_preserves_timing_and_speaker():
    out = translate_segments(SEGMENTS, "en", provider=_FakeProvider())
    assert [(s.start, s.end, s.speaker) for s in out] == [
        (s.start, s.end, s.speaker) for s in SEGMENTS
    ]
    assert out[0].text == "translated:你好"
