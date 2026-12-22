"""录音解码唯一权威差分测试（V3 多模态提前线分片 A）。

PyAV（src.voice.audio_decode）真替换四份手写 wav 解码+线性插值
重采样与两份 ffmpeg 子进程解码。差分口径：

- 16k 单声道 wav 直通与旧手写逐值一致（int16/32768）；
- 48k 立体声下混峰值与旧 mean 等价（rematrix_maxval=1.0，
  默认 swresample +3dB 会削波）；
- 12kHz@48k 混叠音：旧线性插值折叠成 RMS≈0.46 的假 4kHz，
  libswresample 抗混叠后 RMS<0.01；
- 非 wav（flac）无本机 ffmpeg 二进制也能解（旧路子进程依赖）；
- av 缺失 fail-closed 报 EngineUnavailableError，不回退手写；
- wake._require_numpy 旧实现引用未定义 np 必 NameError，回归锁。
"""
from __future__ import annotations

import io
import sys
import wave

import pytest

np = pytest.importorskip("numpy")
pytest.importorskip("av")

from src.common.engines import EngineUnavailableError  # noqa: E402
from src.voice.audio_decode import decode_to_16k_mono  # noqa: E402
from src.voice.wav_codec import samples_to_wav_bytes  # noqa: E402


def _wav_bytes(samples, rate, channels=1):
    arr = np.asarray(samples, dtype=np.float64)
    if channels > 1:
        arr = np.stack([arr] * channels, axis=1)
    buf = io.BytesIO()
    with wave.open(buf, "wb") as wav:
        wav.setnchannels(channels)
        wav.setsampwidth(2)
        wav.setframerate(rate)
        wav.writeframes((np.clip(arr, -1, 1) * 32767).astype("<i2").tobytes())
    return buf.getvalue()


def _sine(freq, rate, seconds=1.0, amp=0.5):
    t = np.arange(int(rate * seconds)) / rate
    return amp * np.sin(2 * np.pi * freq * t)


def test_16k_mono_passthrough_exact():
    sig = _sine(440, 16000).astype(np.float32)
    out = decode_to_16k_mono(samples_to_wav_bytes(sig, 16000))
    assert out.dtype == np.float32 and out.flags["C_CONTIGUOUS"]
    assert len(out) == 16000
    expected = (np.clip(sig, -1, 1) * 32767).astype(np.int16).astype(np.float32) / 32768.0
    assert float(np.max(np.abs(out - expected))) == 0.0


def test_48k_stereo_downmix_matches_old_mean_gain():
    out = decode_to_16k_mono(_wav_bytes(_sine(440, 48000), 48000, channels=2))
    assert len(out) == 16000
    # 旧手写 mean：同相双声道峰值不变（0.5）；默认 swresample 为 0.707。
    assert float(np.max(np.abs(out))) == pytest.approx(0.5, abs=0.01)
    ref = _sine(440, 16000)
    rmse = float(np.sqrt(np.mean((out[100:-100] - ref[100:-100]) ** 2)))
    assert rmse < 0.01


def test_antialiasing_suppresses_foldback():
    out = decode_to_16k_mono(_wav_bytes(_sine(12000, 48000, amp=0.8), 48000))
    assert len(out) == 16000
    # 旧线性插值此音 RMS≈0.46（折叠假信号）；抗混叠后近乎静音。
    assert float(np.sqrt(np.mean(out.astype(np.float64) ** 2))) < 0.01


def test_non_wav_decodes_without_ffmpeg_binary():
    import av

    buf = io.BytesIO()
    container = av.open(buf, mode="w", format="flac")
    stream = container.add_stream("flac", rate=44100)
    stream.codec_context.layout = "mono"
    frame = av.AudioFrame.from_ndarray(
        (_sine(440, 44100, seconds=0.5) * 32767).astype("<i2").reshape(1, -1),
        format="s16",
        layout="mono",
    )
    frame.sample_rate = 44100
    for packet in stream.encode(frame):
        container.mux(packet)
    for packet in stream.encode(None):
        container.mux(packet)
    container.close()
    out = decode_to_16k_mono(buf.getvalue())
    assert len(out) == pytest.approx(8000, abs=200)
    assert float(np.max(np.abs(out))) == pytest.approx(0.5, abs=0.05)


def test_garbage_and_empty_fail_closed():
    with pytest.raises(ValueError):
        decode_to_16k_mono(b"")
    with pytest.raises(ValueError):
        decode_to_16k_mono(b"not audio at all" * 10)


def test_missing_av_fails_closed_no_handwritten_fallback(monkeypatch):
    monkeypatch.setitem(sys.modules, "av", None)
    with pytest.raises(EngineUnavailableError):
        decode_to_16k_mono(_wav_bytes(_sine(440, 16000), 16000))


def test_wake_require_numpy_regression():
    from src.voice import wake

    assert wake._require_numpy() is np


def test_callers_route_through_authority(monkeypatch):
    from src.voice import session, voiceprint, wake

    wav48 = _wav_bytes(_sine(440, 48000, seconds=2.0), 48000, channels=2)
    # voiceprint：48k 立体声过时长/RMS 门，样本为 16k 单声道。
    samples = voiceprint.decode_audio(wav48, "recording.wav")
    assert len(samples) == pytest.approx(32000, abs=10)
    # session 注入分块：0.1s 一块。
    chunks = session.wav_bytes_to_chunks(wav48, chunk_seconds=0.1)
    assert len(chunks) == 20 and all(len(c) == 1600 for c in chunks)
    # wake 验证录音：引擎门与 spots 打桩，解码走真权威。
    monkeypatch.setattr(wake, "_require_kws_available", lambda: None)
    monkeypatch.setattr(wake, "spot_samples", lambda s, r=16000: True)
    result = wake.check_recording(wav48, "recording.wav")
    assert result["detected"] is True
    assert result["duration_seconds"] == pytest.approx(2.0, abs=0.05)


def test_stt_wav_array_fallback_uses_authority(tmp_path):
    from src.voice import stt

    path = tmp_path / "cmd.wav"
    path.write_bytes(_wav_bytes(_sine(440, 48000), 48000, channels=2))
    seen = {}

    class _Seg:
        text = "你好"

    class _Info:
        language = "zh"

    class _Model:
        def transcribe(self, pcm, **kwargs):
            seen["len"] = len(pcm)
            seen["dtype"] = pcm.dtype
            return [_Seg()], _Info()

    segments, lang = stt._transcribe_wav_array(_Model(), str(path), "zh")
    assert [s.text for s in segments] == ["你好"] and lang == "zh"
    assert seen == {"len": 16000, "dtype": np.float32}
