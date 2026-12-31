"""语音活动检测（VAD）唯一权威：全双工打断与说完判定的共用面。

判定（模型路径 env/默认选取、vad_status 三档 tier/detail/engine、
RMS 回落阈值比较、sherpa Silero 配置常数、sherpa 喂入/检出判定、
create_speech_detector 工厂选择与构造失败回落）唯一权威是 TS
核心 ``sidecar/src/vad-judgement.ts``（IPC ``voice.vad``，
global_legacy 信封，双引擎第 186 批 A）；本模块旧判定已删，只做
适配：按旧序探针提取 typed facts（探针布尔、RMS 值、阈值 fact），
模型路径/env 值本地回填不进 IPC，探针异常按 TS 选定来源旧序本地
重抛，核心不可用 fail-closed 绝不编造状态/语音判定。numpy RMS
数值计算、sherpa-onnx 引擎与文件系统探针留 Python 数据面。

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

import math
import os
from pathlib import Path
from typing import Any, Dict, Optional

from src.common.engines import data_dir
from src.common.rate_value import sample_rate_or_default
from src.voice.sherpa_probe import sherpa_available as _engine_present

#: RMS 回落口径：低于此值算静音（float32，麦克风底噪之下）。
#: 阈值值作 typed fact 进 TS 核心比较（monkeypatch 面保留）。
SILENCE_RMS = 0.01

MODEL_ENV = "JARVIS_VAD_MODEL_PATH"
MODEL_FILENAME = "silero_vad.onnx"

_MISSING = object()


def _judge(params: dict[str, Any]) -> dict[str, Any]:
    from src.dual_engine import vad_judgement as _core

    return _core.judge("vad", params)


def _raise_if(verdict: dict[str, Any], errors: dict[str, Any]) -> None:
    if verdict.get("action") == "raise":
        raise errors[verdict["source"]]


def _encode_num(value: Any) -> Any:
    if type(value) is int and not isinstance(value, bool):
        try:
            return float(value)
        except OverflowError:
            return "inf" if value > 0 else "-inf"
    number = float(value)
    if math.isinf(number):
        return "inf" if number > 0 else "-inf"
    if math.isnan(number):
        return "nan"
    return number


def rms(chunk: Any) -> float:
    # Loudness judgement is the volume authority: non-finite
    # samples read as silence, huge finite samples do not
    # overflow the square to Inf (volume-sweep 2026-12-26).
    from src.common.volume_value import rms_volume

    return rms_volume(chunk)


def vad_model_path() -> Path:
    errors: dict[str, Any] = {}
    stripped = None
    stripped_truthy = False
    try:
        raw = (os.environ.get(MODEL_ENV) or "").strip()
        stripped = raw
        stripped_truthy = bool(raw)
    except BaseException as exc:  # noqa: BLE001 - TS selects re-raise
        errors["model_path_env"] = exc
    verdict = _judge({
        "phase": "model_path",
        "error_source": "model_path_env" if errors else None,
        "stripped_truthy": stripped_truthy,
    })
    _raise_if(verdict, errors)
    if verdict["action"] == "use_env":
        return Path(stripped)
    return data_dir() / "voice" / "vad" / MODEL_FILENAME


def vad_status() -> Dict[str, Any]:
    """VAD 如实分档（状态面/前端共用口径，不编可用）。"""
    errors: dict[str, Any] = {}
    model = None
    engine_present = False
    model_is_file = False
    try:
        model = vad_model_path()
    except BaseException as exc:  # noqa: BLE001 - TS selects re-raise
        errors["model_path"] = exc
    if not errors:
        try:
            engine_present = bool(_engine_present())
        except BaseException as exc:  # noqa: BLE001
            errors["engine"] = exc
    if not errors and engine_present:
        try:
            model_is_file = bool(model.is_file())
        except BaseException as exc:  # noqa: BLE001
            errors["model_file"] = exc
    verdict = _judge({
        "phase": "status",
        "model_path_error": "model_path" if "model_path" in errors else None,
        "engine_error": "engine" if "engine" in errors else None,
        "engine_present": engine_present,
        "model_file_error": "model_file" if "model_file" in errors else None,
        "model_is_file": model_is_file,
    })
    _raise_if(verdict, errors)
    if "detail" in verdict:
        detail = verdict["detail"]
    else:
        detail = (
            verdict["detail_prefix"] + str(model)
            + verdict["detail_suffix"]
        )
    return {
        "tier": verdict["tier"],
        "available": verdict["available"],
        "engine": verdict["engine"],
        "model_path": str(model),
        "detail": detail,
    }


class RmsVad:
    """能量回落判定（明确标注，非神经 VAD）。"""

    name = "rms_fallback"
    tier = "rms_fallback"

    def is_speech(self, chunk: Any) -> bool:
        errors: dict[str, Any] = {}
        value = None
        local_result = _MISSING
        facts: dict[str, Any] = {"phase": "rms_speech"}
        try:
            value = rms(chunk)
        except BaseException as exc:  # noqa: BLE001 - TS selects
            errors["rms"] = exc
            facts["rms_error"] = "rms"
        if not errors:
            threshold = SILENCE_RMS
            if type(value) in (int, float, bool) \
                    and type(threshold) in (int, float, bool) \
                    and not (type(value) is int
                             and abs(value) > 2**53) \
                    and not (type(threshold) is int
                             and abs(threshold) > 2**53):
                facts["rms_value"] = _encode_num(value)
                facts["silence_rms"] = _encode_num(threshold)
            else:
                try:
                    local_result = value >= threshold
                    facts["local_speech"] = bool(local_result)
                except BaseException as exc:  # noqa: BLE001
                    errors["compare"] = exc
                    facts["compare_error"] = "compare"
        verdict = _judge(facts)
        _raise_if(verdict, errors)
        if local_result is not _MISSING:
            return local_result
        return verdict["is_speech"]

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
        errors: dict[str, Any] = {}
        sherpa_onnx = None
        path = None
        try:
            import sherpa_onnx as _sherpa_onnx

            sherpa_onnx = _sherpa_onnx
        except BaseException as exc:  # noqa: BLE001 - TS selects
            errors["import"] = exc
        if not errors:
            try:
                path = model_path or vad_model_path()
            except BaseException as exc:  # noqa: BLE001
                errors["model_path"] = exc
        verdict = _judge({
            "phase": "silero_config",
            "error_source": next(iter(errors), None),
        })
        _raise_if(verdict, errors)
        self.name = verdict["name"]
        self.tier = verdict["tier"]
        config = sherpa_onnx.VadModelConfig()
        config.silero_vad.model = str(path)
        config.silero_vad.threshold = verdict["threshold"]
        config.silero_vad.min_silence_duration = \
            verdict["min_silence_duration"]
        config.silero_vad.min_speech_duration = \
            verdict["min_speech_duration"]
        config.sample_rate = sample_rate_or_default(sample_rate)
        self._detector = sherpa_onnx.VoiceActivityDetector(
            config, buffer_size_in_seconds=verdict["buffer_size_in_seconds"]
        )
        self._sample_rate = config.sample_rate

    def is_speech(self, chunk: Any) -> bool:
        import numpy as np

        errors: dict[str, Any] = {}
        facts: dict[str, Any] = {"phase": "sherpa_speech"}
        samples = None
        try:
            samples = np.asarray(chunk, dtype=np.float32)
        except BaseException as exc:  # noqa: BLE001 - TS selects
            errors["asarray"] = exc
            facts["size_error"] = "asarray"
        size_nonzero = False
        if not errors:
            try:
                size_nonzero = bool(samples.size)
            except BaseException as exc:  # noqa: BLE001
                errors["size"] = exc
                facts["size_error"] = "size"
        facts["size_nonzero"] = size_nonzero
        if not errors and size_nonzero:
            try:
                self._detector.accept_waveform(samples)
            except BaseException as exc:  # noqa: BLE001
                errors["feed"] = exc
                facts["feed_error"] = "feed"
        detected_truthy = False
        if not errors:
            try:
                detected = self._detector.is_speech_detected()
            except BaseException as exc:  # noqa: BLE001
                errors["detected"] = exc
                facts["detected_error"] = "detected"
            else:
                try:
                    detected_truthy = bool(detected)
                except BaseException as exc:  # noqa: BLE001
                    errors["bool"] = exc
                    facts["bool_error"] = "bool"
        facts["detected_truthy"] = detected_truthy
        verdict = _judge(facts)
        _raise_if(verdict, errors)
        return verdict["is_speech"]

    def reset(self) -> None:
        self._detector.reset()


def create_speech_detector(sample_rate: int = 16000) -> Any:
    """按分档造 detector：真 VAD 在位用真 VAD，否则 RMS 回落。"""
    errors: dict[str, Any] = {}
    tier_available = False
    try:
        status = vad_status()
        tier_available = bool(status["tier"] == "available")
    except BaseException as exc:  # noqa: BLE001 - TS selects re-raise
        errors["status"] = exc
    verdict = _judge({
        "phase": "factory",
        "error_source": "status" if errors else None,
        "tier_available": tier_available,
    })
    _raise_if(verdict, errors)
    if verdict["action"] == "try_sherpa":
        try:
            return SherpaSileroVad(sample_rate=sample_rate)
        except Exception:  # noqa: BLE001 - 模型坏了回落 RMS，不炸会话
            _judge({"phase": "factory_fallback"})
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
