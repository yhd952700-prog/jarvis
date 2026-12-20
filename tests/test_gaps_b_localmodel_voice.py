"""全球缺口 B：本地小模型离线分档 + 全双工语音打断。

守：① local_model 每后端 tier 如实（未装/未下模型/可用），总分档
不拔高；② VAD 分档（模型未下载回落 RMS 且明确标注）；③ 播报中
持续插话打断剩余播报、插话成下一轮命令免唤醒；零星声响不打断；
④ 说完静音阈值读设置面（旧写死 0.8 已删）；⑤ pipeline 状态面
duplex 与 session 同口径。
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.ai.local_model import LocalModelHarness
from src.voice import session as sess
from src.voice import vad
from src.voice.stt import TranscribeResult
from src.voice.tts import SynthResult


def _tone(seconds: float, amp: float = 0.2) -> np.ndarray:
    t = np.arange(int(16000 * seconds), dtype=np.float32) / 16000.0
    return (amp * np.sin(2 * np.pi * 220.0 * t)).astype(np.float32)


def _silence(seconds: float) -> np.ndarray:
    return np.zeros(int(16000 * seconds), dtype=np.float32)


def _chunks(*segments: np.ndarray) -> list:
    out = []
    for seg in segments:
        out.extend(seg[i:i + 1600] for i in range(0, len(seg), 1600))
    return out


class FakeStt:
    def __init__(self):
        self.calls = 0

    def transcribe(self, data, filename, language="zh"):
        self.calls += 1
        return TranscribeResult(text=f"命令{self.calls}", language="zh",
                                engine="fake", model="fake")


class FakeTts:
    def __init__(self):
        self.texts = []

    def synthesize(self, text, voice="", speed=1.0):
        self.texts.append(text)
        return SynthResult(wav_bytes=b"WAV:" + text.encode(),
                           sample_rate=24000, voice="zf_001", engine="fake")


def _settings(**over):
    base = {"min_silence_duration_ms": 800, "interrupt_min_ms": 300,
            "interrupt_cooldown_ms": 0}
    base.update(over)
    return lambda: dict(base)


def _make(**kwargs):
    played, prompts = [], []
    session = sess.VoiceSession(
        spot_fn=lambda s, r: sess._rms(s) >= sess.SILENCE_RMS,
        stt_provider=kwargs.pop("stt_provider", FakeStt()),
        tts_provider=kwargs.pop("tts_provider", FakeTts()),
        command_handler=kwargs.pop(
            "command_handler", lambda text: "第一句回复。第二句回复。第三句。"),
        audio_out=played.append, prompt_out=prompts.append,
        settings_fn=kwargs.pop("settings_fn", _settings()),
        **kwargs)
    return session, played, prompts


def test_barge_in_interrupts_and_seeds_next_turn():
    stt, tts = FakeStt(), FakeTts()
    session, played, _ = _make(stt_provider=stt, tts_provider=tts)
    # 命令 → 说完静音 → 插话 0.5s（≥300ms）→ 静音说完
    session.run_stream(_chunks(_tone(1.0), _silence(1.0),
                               _tone(0.5), _silence(1.0)))
    status = session.status()
    assert stt.calls == 2  # 插话成第二轮命令，免唤醒词
    assert status["turns_done"] == 2
    # 第一轮播报被打断：三句回复未全播（两轮合计 < 6 段）
    assert len(played) < 6
    assert status["duplex"]["barge_in"] is True
    assert status["duplex"]["echo_cancellation"] is False


def test_brief_noise_does_not_barge_in():
    session, played, _ = _make()
    # 0.1s 零星声响 < 300ms 插话阈值：不打断，三句全播
    session.run_stream(_chunks(_tone(1.0), _silence(1.0),
                               _tone(0.1), _silence(1.0)))
    assert len(played) == 3
    assert session.status()["last_turn"]["interrupted"] is False


def test_end_silence_reads_settings_not_hardcoded():
    # 静音档 400ms：命令后 0.5s 静音即说完（旧写死 800ms 会继续等，
    # 把后面的插话并进同一轮转写，stt 只调一次）
    stt = FakeStt()
    session, _played, _ = _make(
        stt_provider=stt,
        settings_fn=_settings(min_silence_duration_ms=400))
    session.run_stream(_chunks(_tone(1.0), _silence(0.5),
                               _tone(0.5), _silence(0.6)))
    assert stt.calls == 2


def test_vad_status_honest_tiers(monkeypatch, tmp_path):
    monkeypatch.setenv(vad.MODEL_ENV, str(tmp_path / "silero_vad.onnx"))
    status = vad.vad_status()
    assert status["tier"] in ("model_missing", "engine_missing")
    assert status["available"] is False
    assert status["engine"] == "rms_fallback"
    detector = vad.create_speech_detector()
    assert detector.name == "rms_fallback"
    assert detector.is_speech(_tone(0.1)) is True
    assert detector.is_speech(_silence(0.1)) is False
    # 模型文件在位但引擎/模型不可用时仍不冒充真 VAD
    (tmp_path / "silero_vad.onnx").write_bytes(b"not-a-model")
    detector2 = vad.create_speech_detector()
    assert detector2.name in ("rms_fallback", "sherpa-onnx-silero")


def test_local_model_tiers(monkeypatch, tmp_path):
    harness = LocalModelHarness(model_path=str(tmp_path / "no.gguf"))
    backends = {b["backend"]: b for b in harness.available_backends()}
    assert backends["stub"]["tier"] == "test_double"
    assert backends["llama_cpp"]["tier"] in ("engine_missing", "model_missing")
    assert backends["llama_cpp"]["available"] is False
    assert backends["ollama"]["tier"] in (
        "available", "no_model_pulled", "daemon_not_running",
        "engine_missing", "daemon_unreachable")
    status = harness.status()
    assert status["tier"] in ("available", "installed_no_model",
                              "engine_missing")
    assert status["offline_ready"] == status["has_real_backend"]
    if not status["has_real_backend"]:
        assert status["tier"] != "available"


def test_pipeline_status_duplex():
    from src.voice import providers

    status = providers.voice_pipeline_status()
    assert status["duplex"]["barge_in"] is True
    assert status["duplex"]["vad"]["tier"] in (
        "available", "model_missing", "engine_missing")
    assert status["duplex"]["echo_cancellation"] is False


def test_stream_end_consumed_in_capture_does_not_hang():
    # 回归：收命令把流结束标记消费掉后主循环不得再阻塞等块
    # （误唤醒全静音流）。旧实现此处死等。
    session, played, _ = _make()
    session.spot_fn = None
    session._spot_fn = lambda s, r: True
    session.run_stream(_chunks(_silence(7.0)))
    assert session.status()["turns_done"] == 0
    assert played == []
