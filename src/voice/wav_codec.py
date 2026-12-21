"""float32 样本 → 16-bit PCM wav 字节唯一权威（backend-five10 分片D）。

此前 voice.session.samples_to_wav_bytes 与 voice.tts._wav_bytes 两份逐字
相同实现；两处保留原名委托本模块。
"""
from __future__ import annotations

import io
import wave
from typing import Any


def samples_to_wav_bytes(samples: Any, sample_rate: int = 16000) -> bytes:
    """float32 单声道样本 → 16-bit PCM wav 字节。"""
    import numpy as np

    arr = np.asarray(samples, dtype=np.float32)
    pcm = (np.clip(arr, -1.0, 1.0) * 32767).astype(np.int16)
    buf = io.BytesIO()
    with wave.open(buf, "wb") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(int(sample_rate))
        wav.writeframes(pcm.tobytes())
    return buf.getvalue()
