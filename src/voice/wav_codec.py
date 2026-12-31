"""float32 样本 → 16-bit PCM wav 字节唯一权威（backend-five10 分片D）。

此前 voice.session.samples_to_wav_bytes 与 voice.tts._wav_bytes 两份逐字
相同实现；两处保留原名委托本模块。
"""
from __future__ import annotations

import io
import wave
from typing import Any

from src.common.audio_value import wav_samples_or_raise
from src.common.rate_value import sample_rate_or_default


def samples_to_wav_bytes(samples: Any, sample_rate: int = 16000) -> bytes:
    """float32 单声道样本 → 16-bit PCM wav 字节。

    Bad sample rates (0/negative/NaN/huge) land on 16000 instead of
    crashing the wav header (rate-sweep 2026-12-26).
    """
    import numpy as np

    # Shape judged by the audio_value authority: 2-D stereo used
    # to interleave silently into mono, None/scalar became one
    # frame, bool/str/object leaked raw numpy errors
    # (audio-check 2026-12-26).
    arr = np.asarray(wav_samples_or_raise(samples), dtype=np.float32)
    # NaN samples are silence, never an int-cast coin flip
    # (volume-sweep 2026-12-26); Inf clips to full scale.
    arr = np.nan_to_num(arr, nan=0.0, posinf=1.0, neginf=-1.0)
    pcm = (np.clip(arr, -1.0, 1.0) * 32767).astype(np.int16)
    buf = io.BytesIO()
    with wave.open(buf, "wb") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(sample_rate_or_default(sample_rate))
        wav.writeframes(pcm.tobytes())
    return buf.getvalue()
