"""Bot 可调用的语音工具：耳朵和嘴（能力阶段，宪章决定 ④ 第三项）。

本模块只提供**两件工具函数**；工具的注册（Tool 对象、schema、分档）
走既有插件工具口径，见 ``plugin_tools.build_plugin_tools()`` 与
``src/gateway/chat_tool_settings.py`` 的 ``CHAT_TOOL_GRADES``。

两件工具（capability ``voice.*``）：
================  =================================  ======================
``voice_transcribe`` 音频文件 -> 文字（本机 faster-whisper，离线）
``voice_speak``      文字 -> wav 文件（本机 kokoro-onnx）
================  =================================  ======================

诚实边界（不假装）：
- 只读本机已存在的音频文件；不支持 URL、不下载、不录音（无硬件）。
- speak 只写数据目录 ``voice/out/`` 下的 wav；显式 out_path 须在数据
  目录内，写到别处一律拒绝。
- 引擎/模型缺失、格式不支持、文字为空时 success False + 中文原因，
  不编结果、不静默出声。
"""

from __future__ import annotations

import time
from pathlib import Path
from typing import Any, Dict

from src.common.engines import data_dir
from src.voice.stt import transcribe_audio
from src.voice.tts import DEFAULT_VOICE, synthesize_speech, tts_status


def _ok(payload: Dict[str, Any]) -> Dict[str, Any]:
    out = {"success": True}
    out.update(payload)
    return out


def _fail(status: str, error: str) -> Dict[str, Any]:
    return {"success": False, "status": status, "error": error}


def voice_transcribe(
    audio_path: str = "", language: str = "zh", **kwargs: Any
) -> Dict[str, Any]:
    """音频文件 -> 文字（本机 faster-whisper，离线；引擎缺失诚实报错）。"""
    path = Path(audio_path or "")
    if not path.is_file():
        return _fail("failed", f"找不到录音文件：{audio_path or '（空）'}。")
    try:
        data = path.read_bytes()
    except OSError as exc:
        return _fail("failed", f"读录音文件失败：{exc}")
    try:
        result = transcribe_audio(data, path.name, language)
    except Exception as exc:  # noqa: BLE001 - 诚实失败，不编结果
        return _fail("failed", str(exc)[:300])
    return _ok(
        {
            "status": "ok",
            "text": result.text,
            "language": result.language,
            "engine": result.engine,
            "model": result.model,
        }
    )


def voice_speak(
    text: str = "",
    voice: str = "",
    speed: float = 1.0,
    out_path: str = "",
    **kwargs: Any,
) -> Dict[str, Any]:
    """文字 -> wav 文件（本机 kokoro-onnx；缺失诚实报错，不静默出声）。"""
    try:
        speed_value = float(speed)
    except (TypeError, ValueError):
        return _fail("failed", f"语速须是数字，收到 {speed!r}。")
    if not (voice or '').strip():
        # 未指定声音时用本机模型文件实测的默认声音（v1.1-zh 是 zf_001，
        # v1.0 是起名字的声音），不写死。
        voice = tts_status()['voice'] or DEFAULT_VOICE
    try:
        result = synthesize_speech(text, voice, speed_value)
    except Exception as exc:  # noqa: BLE001 - 诚实失败，不编结果
        return _fail("failed", str(exc)[:300])
    base = data_dir()
    out_dir = base / "voice" / "out"
    if out_path:
        target = Path(out_path)
        try:
            target.resolve().relative_to(base.resolve())
        except ValueError:
            return _fail("failed", "out_path 须在数据目录内，写到别处一律拒绝。")
        try:
            target.parent.mkdir(parents=True, exist_ok=True)
        except OSError as exc:
            return _fail("failed", f"建输出目录失败：{exc}")
    else:
        try:
            out_dir.mkdir(parents=True, exist_ok=True)
        except OSError as exc:
            return _fail("failed", f"建输出目录失败：{exc}")
        target = out_dir / f"voice-{int(time.time())}.wav"
    try:
        target.write_bytes(result.wav_bytes)
    except OSError as exc:
        return _fail("failed", f"写 wav 文件失败：{exc}")
    return _ok(
        {
            "status": "ok",
            "path": str(target),
            "voice": result.voice,
            "engine": result.engine,
            "sample_rate": result.sample_rate,
            "chars": len((text or "").strip()),
        }
    )
