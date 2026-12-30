"""Bot 可调用的语音工具：耳朵和嘴（能力阶段，宪章决定 ④ 第三项）。

本模块只提供**两件工具函数**；工具的注册（Tool 对象、schema、分档）
走既有插件工具口径，见 ``plugin_tools.build_plugin_tools()`` 与
``src/gateway/chat_tool_settings.py`` 的 ``CHAT_TOOL_GRADES``。

两件工具（capability ``voice.*``）：
================  =================================  ======================
``voice_transcribe`` 音频文件 -> 文字（本机 faster-whisper，离线）
``voice_speak``      文字 -> wav 文件（默认本机 kokoro-onnx；云端
                  provider 启用时走云端合成，成本上限见 providers）
================  =================================  ======================

诚实边界（不假装）：
- 只读本机已存在的音频文件；不支持 URL、不下载、不录音（无硬件）。
- speak 只写数据目录 ``voice/out/`` 下的 wav；显式 out_path 须在数据
  目录内，写到别处一律拒绝。
- 引擎/模型缺失、格式不支持、文字为空时 success False + 中文原因，
  不编结果、不静默出声。
- speak 走 provider 抽象（与 ``POST /v1/voice/speak`` 同一路）：本机
  默认中文 Kokoro；云端启用时英文也能读，但每次调用都带预估成本
  字段（``estimated_cost_usd``），超日/月上限时 success False +
  status ``budget_exceeded``，调用前拒绝、不花钱。
"""

from __future__ import annotations

import time
from typing import Any, Dict

from src.common.atomic_write import atomic_write_bytes
from src.common.engines import data_dir
from src.voice.providers import TtsBudgetExceededError, get_tts_provider
from src.common.voice_shape_value import (
    MAX_RECORDING_BYTES,
    MAX_SYNTH_WAV_BYTES,
    bounded_text_or_empty,
    cost_or_zero,
    language_input_or_raise,
    result_field_or_none,
    sample_rate_or_zero,
    voice_name_input_or_raise,
    voice_path_or_none,
)
from src.voice.stt import transcribe_audio
from src.ai.tools.base import tool_fail as _fail, tool_ok as _ok


def voice_transcribe(
    audio_path: str = "", language: str = "zh", **kwargs: Any
) -> Dict[str, Any]:
    """音频文件 -> 文字（本机 faster-whisper，离线；引擎缺失诚实报错）。"""
    path = voice_path_or_none(audio_path)
    if path is None or not path.is_file():
        return _fail("failed", "找不到录音文件，请确认路径再试。")
    try:
        language = language_input_or_raise(language)
    except ValueError:
        return _fail("failed", "转写语言不对，请换一种语言再试。")
    try:
        # Capped read: a huge file never materialises whole
        # before the downstream 25MiB judgement.
        with path.open("rb") as fh:
            data = fh.read(MAX_RECORDING_BYTES + 1)
        if len(data) > MAX_RECORDING_BYTES:
            return _fail("failed", "录音文件太大了，请换一段短的再试。")
    except OSError as exc:
        return _fail("failed", f"读录音文件失败（{type(exc).__name__}）。")
    try:
        result = transcribe_audio(data, path.name, language)
    except Exception as exc:  # noqa: BLE001 - 诚实失败，不编结果
        return _fail("failed", f"转写失败（{type(exc).__name__}）。")
    return _ok(
        {
            "status": "ok",
            "text": bounded_text_or_empty(
                result_field_or_none(result, "text"), 100_000),
            "language": bounded_text_or_empty(
                result_field_or_none(result, "language"), 32),
            "engine": bounded_text_or_empty(
                result_field_or_none(result, "engine")),
            "model": bounded_text_or_empty(
                result_field_or_none(result, "model")),
        }
    )


def voice_speak(
    text: str = "",
    voice: str = "",
    speed: float = 1.0,
    out_path: str = "",
    **kwargs: Any,
) -> Dict[str, Any]:
    """文字 -> wav 文件（provider 抽象：本机 kokoro-onnx 默认；云端启用时
    走云端合成、带成本上限；缺失诚实报错，不静默出声）。"""
    from src.common.ratio_value import bounded_ratio

    if type(text) is not str or not text.strip() \
            or len(text) > 200_000:
        return _fail("failed", "要读的文字不对，请给我一段文字再试。")
    try:
        voice = voice_name_input_or_raise(voice)
    except ValueError:
        return _fail("failed", "音色不对，请换一个音色再试。")
    out_target = None
    if out_path:
        out_target = voice_path_or_none(out_path)
        if out_target is None:
            return _fail("failed", "out_path 不对，请确认路径再试。")
    speed_value = bounded_ratio(speed, low=0.5, high=2.0)
    if speed_value is None:
        return _fail("failed", "语速须是 0.5–2.0 的数字。")
    # Space 只认服务端上下文（runtime 绑定的 contextvar，kernel_tools
    # 同先例）；调用方自报 space_id 不作数，防冒充他 Space 归属。
    # 判定 observed 恒账户总额，归属只影响拆分记账、不影响拦截。
    try:
        from src.kernels.memory import current_memory_space_id

        raw_space = current_memory_space_id()
        space_id = bounded_text_or_empty(raw_space, 256)
    except Exception:  # noqa: BLE001 - 无上下文即未绑
        space_id = ""
    if space_id == "global":
        space_id = ""
    try:
        # provider 抽象：local 时空音色回落到本机默认声音（与旧行为一致），
        # openai 时空音色回落到云端配置的默认音色；成本上限在 provider 内
        # 调用前检查，超限抛 TtsBudgetExceededError（不发请求、不花钱）。
        if space_id:
            result = get_tts_provider().synthesize(
                text, voice or "", speed_value, space_id=space_id
            )
        else:
            result = get_tts_provider().synthesize(text, voice or "", speed_value)
    except TtsBudgetExceededError:
        return _fail("budget_exceeded", "语音合成已达成本上限，已拒绝。")
    except Exception as exc:  # noqa: BLE001 - 诚实失败，不编结果
        # tools-install-clear 2026-12-27：Kokoro 模型未装时回退本机
        # Piper 外部进程（GPL 不进包、用户本机已装才用）；Piper 也
        # 不可用则如实报原失败，不编结果。成本上限不回退（上面已拒）。
        try:
            from src.ai.tools.oss_tools import tts_piper

            fb = tts_piper(text.strip())
        except Exception:
            fb = None
        if type(fb) is dict and fb.get("success") is True:
            return _ok({
                "status": "ok",
                "path": bounded_text_or_empty(fb.get("path")),
                "voice": "",
                "engine": "piper",
                "sample_rate": 22050,
                "chars": len(text.strip()),
                "estimated_cost_usd": 0.0,
                "space_id": space_id,
            })
        return _fail("failed", f"语音合成失败（{type(exc).__name__}）。")
    base = data_dir()
    out_dir = base / "voice" / "out"
    if out_target is not None:
        target = out_target
        try:
            target.resolve().relative_to(base.resolve())
        except ValueError:
            return _fail("failed", "out_path 须在数据目录内，写到别处一律拒绝。")
        try:
            target.parent.mkdir(parents=True, exist_ok=True)
        except OSError as exc:
            return _fail("failed", f"建输出目录失败（{type(exc).__name__}）。")
    else:
        try:
            out_dir.mkdir(parents=True, exist_ok=True)
        except OSError as exc:
            return _fail("failed", f"建输出目录失败（{type(exc).__name__}）。")
        target = out_dir / f"voice-{int(time.time())}.wav"
    wav_bytes = result_field_or_none(result, "wav_bytes")
    if type(wav_bytes) not in (bytes, bytearray, memoryview) \
            or not 0 < len(wav_bytes) <= MAX_SYNTH_WAV_BYTES:
        return _fail("failed", "语音合成结果不对，请重试。")
    try:
        atomic_write_bytes(target, bytes(wav_bytes))
    except OSError as exc:
        return _fail("failed", f"写 wav 文件失败（{type(exc).__name__}）。")
    return _ok(
        {
            "status": "ok",
            "path": str(target),
            "voice": bounded_text_or_empty(
                result_field_or_none(result, "voice")),
            "engine": bounded_text_or_empty(
                result_field_or_none(result, "engine")),
            "sample_rate": sample_rate_or_zero(
                result_field_or_none(result, "sample_rate")),
            "chars": len(text.strip()),
            # 本次预估成本（USD；本机引擎为 0.0，云端按字符计价）：调用
            # 方不用再猜这句花了多少钱。
            "estimated_cost_usd": cost_or_zero(
                result_field_or_none(result, "estimated_cost_usd")),
            "space_id": space_id,
        }
    )
