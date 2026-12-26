"""Volume-sweep 2026-12-26: loudness must never fail open.

Audio volume judgement in this repo is amplitude/RMS: the VAD
silence threshold, the voiceprint/wake "too quiet" gates, and the
float->PCM16 wav conversion. A NaN RMS made ``rms < MIN_RMS``
False, so corrupt recordings bypassed the too-quiet gate; Inf or
huge samples overflowed the square to Inf and read as maximum
loudness; NaN samples hit the int16 cast (platform-dependent,
RuntimeWarning). Non-finite volume reads as silence (0.0),
fail-closed; finite loudness computes without overflow.
"""
import io
import math
import struct
import warnings
import wave

import pytest

NAN = float("nan")
INF = float("inf")


def test_volume_value_authority():
    from src.common.volume_value import (
        clamped_amplitude, rms_volume, volume_or_default)

    assert clamped_amplitude(0.5) == 0.5
    assert clamped_amplitude(2.0) == 1.0
    assert clamped_amplitude(-2.0) == -1.0
    for bad in (NAN, INF, -INF, True, "junk", None):
        assert clamped_amplitude(bad) == 0.0
    assert volume_or_default(0.8, 0.5) == 0.8
    assert volume_or_default(0, 0.5) == 0.0  # explicit mute kept
    for bad in (NAN, INF, -0.5, 1.5, True, "junk", None):
        assert volume_or_default(bad, 0.5) == 0.5

    assert rms_volume([]) == 0.0
    assert rms_volume([0.0, 0.0]) == 0.0
    assert rms_volume([1.0, -1.0]) == 1.0
    assert math.isclose(rms_volume([0.5] * 100), 0.5)
    # Corrupt samples read as silence, never maximum loudness.
    for bad in ([NAN], [INF], [-INF], [0.5, NAN], [True]):
        assert rms_volume(bad) == 0.0
    # Huge finite samples compute without square overflow.
    huge = rms_volume([1e308, 1e308])
    assert math.isfinite(huge) and math.isclose(huge, 1e308)
    tiny = rms_volume([1e-308, 1e-308])
    assert math.isclose(tiny, 1e-308)


def test_wav_codec_nonfinite_samples_silent_or_clipped():
    from src.voice.wav_codec import samples_to_wav_bytes

    with warnings.catch_warnings():
        warnings.simplefilter("error")
        data = samples_to_wav_bytes(
            [NAN, INF, -INF, 2.0, -2.0, 0.5], sample_rate=16000)
    with wave.open(io.BytesIO(data), "rb") as wav:
        frames = wav.readframes(wav.getnframes())
    pcm = struct.unpack("<6h", frames)
    assert pcm[0] == 0  # NaN -> silence, deterministic, no warning
    assert pcm[1] == 32767
    assert pcm[2] == -32767
    assert pcm[3] == 32767
    assert pcm[4] == -32767
    assert pcm[5] == int(0.5 * 32767)


def test_vad_rms_nonfinite_and_huge():
    from src.voice.vad import rms

    assert rms([]) == 0.0
    assert math.isclose(rms([0.5, -0.5]), 0.5)
    for bad in ([NAN], [INF], [0.5, NAN]):
        assert rms(bad) == 0.0
    huge = rms([1e30, 1e30])  # float32 square used to overflow to inf
    assert math.isfinite(huge) and math.isclose(huge, 1e30, rel_tol=1e-6)


def test_too_quiet_gates_reject_corrupt_samples(monkeypatch):
    import numpy as np

    import src.voice.audio_decode as audio_decode
    import src.voice.voiceprint as voiceprint
    import src.voice.wake as wake

    for corrupt in (NAN, INF):
        samples = np.full(16000, corrupt, dtype=np.float32)
        monkeypatch.setattr(
            audio_decode, "decode_to_16k_mono", lambda data: samples)
        with pytest.raises(ValueError, match="太轻"):
            voiceprint.decode_audio(b"fake", "recording.wav")
        monkeypatch.setattr(wake, "_require_kws_available", lambda: None)
        with pytest.raises(ValueError, match="太轻"):
            wake.check_recording(b"fake", "recording.wav")

    # A genuinely audible recording still passes the voiceprint gate.
    loud = np.full(16000, 0.5, dtype=np.float32)
    monkeypatch.setattr(
        audio_decode, "decode_to_16k_mono", lambda data: loud)
    assert voiceprint.decode_audio(b"fake", "recording.wav") is loud
