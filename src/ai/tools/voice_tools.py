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
from pathlib import Path
from typing import Any, Dict

from src.common.engines import data_dir
from src.voice.providers import TtsBudgetExceededError, get_tts_provider
from src.voice.stt import transcribe_audio
from src.ai.tools.base import tool_ok as _ok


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
    """文字 -> wav 文件（provider 抽象：本机 kokoro-onnx 默认；云端启用时
    走云端合成、带成本上限；缺失诚实报错，不静默出声）。"""
    try:
        speed_value = float(speed)
    except (TypeError, ValueError):
        return _fail("failed", f"语速须是数字，收到 {speed!r}。")
    # Space 只认服务端上下文（runtime 绑定的 contextvar，kernel_tools
    # 同先例）；调用方自报 space_id 不作数，防冒充他 Space 归属。
    # 判定 observed 恒账户总额，归属只影响拆分记账、不影响拦截。
    try:
        from src.kernels.memory import current_memory_space_id

        space_id = str(current_memory_space_id() or "").strip()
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
    except TtsBudgetExceededError as exc:
        return _fail("budget_exceeded", str(exc))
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
            # 本次预估成本（USD；本机引擎为 0.0，云端按字符计价）：调用
            # 方不用再猜这句花了多少钱。
            "estimated_cost_usd": result.estimated_cost_usd,
            "space_id": space_id,
        }
    )
