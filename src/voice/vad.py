"""语音活动检测（VAD）唯一权威：全双工打断与说完判定的共用面。

成熟核心优先（不要自研先）：sherpa-onnx（Apache-2.0，已是运行期
依赖）内置 Silero VAD（模型 MIT，约 2MB，文件不进仓、不随包带走，
落 ``<数据目录>/voice/vad/silero_vad.onnx``，或环境变量
``JARVIS_VAD_MODEL_PATH`` 指向用户已有的模型文件）。引擎与模型都
在位时用真 VAD；缺任何一样，如实分档并回落到能量（RMS）判定——
回落明确标 ``rms_fallback``，绝不把 RMS 冒充神经 VAD。

分档（``vad_status``）：
* ``available``       sherpa-onnx + silero 模型都在位，真 VAD；
* ``model_missing``   引擎在位、模型文件不在（下载/放置后即真 VAD）；
* ``engine_missing``  sherpa-onnx 没装（随包正式功能，正常不该出现）。

RMS 阈值与计算只此一份（旧 session 私有 ``_rms``/``SILENCE_RMS``
已删，session 改走本模块 detector）。
"""

from __future__ import annotations

import importlib.util
import os
from pathlib import Path
from typing import Any, Dict, Optional

from src.common.engines import data_dir

#: RMS 回落口径：低于此值算静音（float32，麦克风底噪之下）。
SILENCE_RMS = 0.01

MODEL_ENV = "JARVIS_VAD_MODEL_PATH"
MODEL_FILENAME = "silero_vad.onnx"


def rms(chunk: Any) -> float:
    import numpy as np

    arr = np.asarray(chunk, dtype=np.float32)
    if arr.size == 0:
        return 0.0
    return float(np.sqrt(np.mean(arr * arr)))


def vad_model_path() -> Path:
    raw = (os.environ.get(MODEL_ENV) or "").strip()
    if raw:
        return Path(raw)
    return data_dir() / "voice" / "vad" / MODEL_FILENAME


def _engine_present() -> bool:
    return importlib.util.find_spec("sherpa_onnx") is not None


def vad_status() -> Dict[str, Any]:
    """VAD 如实分档（状态面/前端共用口径，不编可用）。"""
    model = vad_model_path()
    if not _engine_present():
        tier = "engine_missing"
        detail = "sherpa-onnx 引擎未安装，打断/说完判定回落能量（RMS）口径"
    elif not model.is_file():
        tier = "model_missing"
        detail = (
            f"Silero VAD 模型未下载（放到 {model} 后即启用真 VAD），"
            "当前回落能量（RMS）口径"
        )
    else:
        tier = "available"
        detail = "sherpa-onnx Silero VAD 可用（本机离线）"
    return {
        "tier": tier,
        "available": tier == "available",
        "engine": "sherpa-onnx-silero" if tier == "available" else "rms_fallback",
        "model_path": str(model),
        "detail": detail,
    }


class RmsVad:
    """能量回落判定（明确标注，非神经 VAD）。"""

    name = "rms_fallback"
    tier = "rms_fallback"

    def is_speech(self, chunk: Any) -> bool:
        return rms(chunk) >= SILENCE_RMS

    def reset(self) -> None:
        pass


class SherpaSileroVad:
    """sherpa-onnx VoiceActivityDetector（Silero 模型）流式判定。

    逐块喂样本，用 detector.is_speech_detected() 读当前判定；
    构造失败（模型损坏/版本不合）抛错由工厂回落并如实分档，
    不在会话中途假装真 VAD。
    """

    name = "sherpa-onnx-silero"
    tier = "available"

    def __init__(self, model_path: Optional[Path] = None, sample_rate: int = 16000):
        import sherpa_onnx

        path = model_path or vad_model_path()
        config = sherpa_onnx.VadModelConfig()
        config.silero_vad.model = str(path)
        config.silero_vad.threshold = 0.5
        config.silero_vad.min_silence_duration = 0.1
        config.silero_vad.min_speech_duration = 0.1
        config.sample_rate = sample_rate
        self._detector = sherpa_onnx.VoiceActivityDetector(
            config, buffer_size_in_seconds=30
        )
        self._sample_rate = sample_rate

    def is_speech(self, chunk: Any) -> bool:
        import numpy as np

        samples = np.asarray(chunk, dtype=np.float32)
        if samples.size:
            self._detector.accept_waveform(samples)
        return bool(self._detector.is_speech_detected())

    def reset(self) -> None:
        self._detector.reset()


def create_speech_detector(sample_rate: int = 16000) -> Any:
    """按分档造 detector：真 VAD 在位用真 VAD，否则 RMS 回落。"""
    status = vad_status()
    if status["tier"] == "available":
        try:
            return SherpaSileroVad(sample_rate=sample_rate)
        except Exception:  # noqa: BLE001 - 模型坏了回落 RMS，不炸会话
            return RmsVad()
    return RmsVad()


__all__ = [
    "SILENCE_RMS",
    "MODEL_ENV",
    "rms",
    "vad_model_path",
    "vad_status",
    "RmsVad",
    "SherpaSileroVad",
    "create_speech_detector",
]
