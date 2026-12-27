"""语音对话调参设置适配层：判定唯一权威在 TS 核心，本模块只做存取。

静音阈值（说完多久算说完）与打断阈值不能写死在代码里：真机实测
（安静房间 / 开电视 / 外放）后才能定默认值。本文件只管存取，
默认值仍是设计稿的起步值：静音 800ms、插话持续 300ms、打断冷却 500ms。

判定（静音四档成员、插话/冷却区间、存档值清洗、环境变量
``JARVIS_VAD_MIN_SILENCE_MS`` 覆盖裁定）已真移植到
``sidecar/src/voice-settings.ts``（Paperclip MIT validator 判定形式，
目录级许可核见 sidecar/NOTICE.md），Python 判定已删除（24161 例
差分对拍旧判定 0 不一致）。本模块保留文件存取、JSON 解析与用户
文案，经 ``src/dual_engine/voice_settings.py`` 调 TS 核心；只把
typed facts（值类型 + 数值）与环境变量原值送进 IPC，文件路径/
音频/转写/凭证不进。核心不可用时 fail-closed 抛错：绝不编造
调参结论、绝不本地猜合法值。

落盘：``<数据目录>/voice/settings.json``（只含数字，不含音频、不含密钥）。
环境变量仍可覆盖静音阈值（只认 400/600/800/1200 四档，其余值
忽略并当作没设）；被环境变量覆盖时，界面会收到 ``env_override``
标记并提示「改了不生效」。
"""

from __future__ import annotations

import math
import os
from pathlib import Path
from typing import Any, Dict

from src.common.atomic_write import atomic_write_json, exclusive_file_lock
from src.common.engines import data_dir
from src.common.settings_value import (
    judged_settings_document, judged_voice_save,
    voice_load_verdict, voice_validate_verdict)

#: 7-5 §5.1 的调参办法：min_silence_duration_ms 只在这四档里跑，
#: 数“切早了”和“切晚了”各多少次，取两者都最少的那档写进设置。
#: 档位成员判定在 TS 核心；此表只供界面下发与文案。
SILENCE_OPTIONS_MS = (400, 600, 800, 1200)

#: 起步默认值（设计稿 §5.1 / §4.2）：对话场景下 800ms 起步。
DEFAULT_MIN_SILENCE_MS = 800
DEFAULT_INTERRUPT_MIN_MS = 300
DEFAULT_INTERRUPT_COOLDOWN_MS = 500

_ENV_MIN_SILENCE = "JARVIS_VAD_MIN_SILENCE_MS"

_MISSING = object()


def settings_path() -> Path:
    return data_dir() / "voice" / "settings.json"


def _client(client: Any) -> Any:
    if client is not None:
        return client
    from src.dual_engine.voice_settings import default_client

    return default_client()


def _fact(value: Any) -> Dict[str, Any]:
    """形状转换：Python 值 -> typed fact（类型 + 数值），不做判定。"""
    if value is _MISSING:
        return {"kind": "missing", "value": None}
    if value is None:
        return {"kind": "null", "value": None}
    if isinstance(value, bool):
        return {"kind": "bool", "value": value}
    if isinstance(value, int):
        return {"kind": "int", "value": str(value)}
    if isinstance(value, float):
        if math.isfinite(value):
            return {"kind": "float", "value": value}
        tag = "nan" if math.isnan(value) else ("inf" if value > 0 else "-inf")
        return {"kind": "float", "value": tag}
    if isinstance(value, str):
        return {"kind": "string", "value": None}
    return {"kind": "other", "value": None}


def _call(client: Any, method: str, params: Dict[str, Any]) -> Dict[str, Any]:
    from src.dual_engine.voice_settings import GLOBAL_SPACE

    return _client(client).call(method, GLOBAL_SPACE, params)


def validate_voice_settings(
    *,
    min_silence_duration_ms: Any,
    interrupt_min_ms: Any = DEFAULT_INTERRUPT_MIN_MS,
    interrupt_cooldown_ms: Any = DEFAULT_INTERRUPT_COOLDOWN_MS,
    client: Any = None,
) -> str | None:
    """保存校验裁定（TS 唯一权威）：合法返回 None，否则返回首拒字段。"""
    verdict = _call(client, "validate_save", {
        "silence": _fact(min_silence_duration_ms),
        "interrupt_min": _fact(interrupt_min_ms),
        "cooldown": _fact(interrupt_cooldown_ms),
    })
    return voice_validate_verdict(verdict)


def load_voice_settings(client: Any = None) -> Dict[str, Any]:
    """读当前生效的语音调参（含来源标记；读不到文件时返回默认值）。"""
    stored: Dict[str, Any] = {}
    path = settings_path()
    try:
        if path.is_file() and path.stat().st_size <= 1_048_576:
            stored = judged_settings_document(
                path.read_text(encoding="utf-8"))
    except OSError:
        stored = {}
    silence = stored.get("min_silence_duration_ms", _MISSING)
    interrupt_min = stored.get("interrupt_min_ms", _MISSING)
    cooldown = stored.get("interrupt_cooldown_ms", _MISSING)
    verdict = _call(client, "resolve_load", {
        "silence": _fact(silence),
        "interrupt_min": _fact(interrupt_min),
        "cooldown": _fact(cooldown),
        "env_raw": os.environ.get(_ENV_MIN_SILENCE),
    })
    resolved = voice_load_verdict(verdict, {
        "silence": None if silence is _MISSING else silence,
        "interrupt_min": None if interrupt_min is _MISSING
        else interrupt_min,
        "cooldown": None if cooldown is _MISSING else cooldown,
    })
    return {
        "min_silence_duration_ms": resolved["min_silence_duration_ms"],
        "interrupt_min_ms": resolved["interrupt_min_ms"],
        "interrupt_cooldown_ms": resolved["interrupt_cooldown_ms"],
        "env_override": {
            "min_silence_duration_ms": resolved["env_override"]
        },
        "silence_options_ms": list(SILENCE_OPTIONS_MS),
        "note": (
            "静音满这么久算说完，自动停录送转写；400/600/800/1200 四档，"
            "按真机实测（切早/切晚次数）选，默认 800ms。"
        ),
    }


def save_voice_settings(
    *,
    min_silence_duration_ms: int,
    interrupt_min_ms: int = DEFAULT_INTERRUPT_MIN_MS,
    interrupt_cooldown_ms: int = DEFAULT_INTERRUPT_COOLDOWN_MS,
    client: Any = None,
) -> Dict[str, Any]:
    """保存语音调参（只认合法值；非法值抛 ValueError，不落盘）。"""
    refused = validate_voice_settings(
        min_silence_duration_ms=min_silence_duration_ms,
        interrupt_min_ms=interrupt_min_ms,
        interrupt_cooldown_ms=interrupt_cooldown_ms,
        client=client,
    )
    if refused == "silence":
        raise ValueError("静音阈值只能是 400 / 600 / 800 / 1200（毫秒）。")
    if refused == "interrupt_min":
        raise ValueError("插话持续时长只能是 100–1000 毫秒。")
    if refused == "cooldown":
        raise ValueError("打断冷却只能是 0–2000 毫秒。")
    payload = judged_voice_save(min_silence_duration_ms,
                                interrupt_min_ms,
                                interrupt_cooldown_ms)
    if payload is None:
        raise ValueError("语音调参值无效，未落盘。")
    path = settings_path()
    # 整值覆盖也须跨进程串行 + 原子替换：裸 write_text 先截断，
    # 并发读者会读到半份 JSON 回落默认值，两个写者还会互相撕裂。
    with exclusive_file_lock(f"{path}.lock", description="语音设置"):
        atomic_write_json(path, payload)
        try:
            os.chmod(path, 0o600)
        except OSError:
            pass
    return load_voice_settings(client=client)


def vad_min_silence_ms(client: Any = None) -> int:
    """转写用的 min_silence_duration_ms：设置值（环境变量优先）。"""
    return int(load_voice_settings(client=client)["min_silence_duration_ms"])
