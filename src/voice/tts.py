"""文字转语音（TTS）：Kokoro-82M（Apache-2.0，代码与权重同许可）。

判定（句界切分、ONNX 模型套首套选取、tts_status 引擎选取/声音
回落/hint、文本空/上限/声音白名单门、语速门、引擎分派、Kokoro
版号选取与 misaki/引擎失败包装、torch 空 chunks 门）唯一权威是
TS 核心 ``sidecar/src/tts-judgement.ts``（IPC ``voice.tts``，
global_legacy 信封，双引擎第 184 批 A）；本模块旧判定已删，只做
适配：按旧序探针提取 typed facts（逐字符类别码、探针布尔、计数、
长度），朗读文本/模型声音名/wav 字节本地回填不进 IPC，探针异常
按 TS 选定来源旧序本地重抛，核心不可用 fail-closed 绝不编造
状态/声音/音频。Kokoro/misaki/numpy 合成数据面留 Python。

实现走 ``kokoro-onnx``（轻量，不拉 torch）；torch 版 ``kokoro`` 作后路。
模型文件**不在代码仓里**：第一次合成前，把下面两个文件下到
``<数据目录>/voice/kokoro/``（来源：kokoro-onnx 的模型文件发布页
https://github.com/thewh1teagle/kokoro-onnx/releases/tag/model-files-v1.1；
注意 hexgrad/Kokoro-82M 主仓只有 ``.pth`` 权重，没有 ``.onnx`` 文件）：

* ``kokoro-v1.1-zh.onnx``（约 310MB，FP32；FP16 约 155MB）
* ``voices-v1.1-zh.bin``（声音数据，约 51MB）

中文声音（实测为准，见下）：v1.1-zh 的声音是编号式的（zf_001…zf_099
女声、zm_009…zm_100 男声），默认 ``zf_001``（女声）；v1.0 的
``voices-v1.0.bin`` 才是起名字的 8 个中文声音（zf_xiaobei /
zf_xiaoni / zf_xiaoxiao / zf_xiaoyi / zm_yunjian / zm_yunxi /
zm_yunxia / zm_yunyang）。本模块优先用 v1.1-zh（中文更好），
``GET /v1/voice/status`` 返回的 ``voices_zh`` 永远是本机模型文件里
真实有的声音名，不写死。

许可提醒：中文发音要走 ``misaki[zh]``，且 kokoro-onnx 的中文音素转换
依赖系统 ``espeak-ng``（GPL-3.0）——实测：没装 espeak-ng 时中文合成
直接报 ``language "zh-cn" is not supported by the espeak backend``。
espeak-ng **不随安装包分发**，用户自行安装；缺失时中文合成明确报错，
不静默出声。英文不需要 espeak-ng。
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Optional

from src.common.engines import EngineUnavailableError, data_dir
from src.common.rate_value import sample_rate_or_default

#: 单次合成上限：2000 字；再长请分段，前端按句切分后逐段播。
#: 上限值作 typed fact 进 TS 核心比较（monkeypatch 面保留）。
MAX_TEXT_CHARS = 2000


def _judge(params: dict[str, Any]) -> dict[str, Any]:
    from src.dual_engine import tts_judgement as _core

    return _core.judge("tts", params)


def split_sentences(text: str) -> list:
    """把一段回复切成一句一句（保留句末标点）。

    句界判定在 TS 核心；本适配只提取逐字符类别事实（非字母数字
    字符的码点 + 空白标志，原文不进 IPC）并按核心回的候选段
    本地切片 strip 回填。
    """
    from src.common.voice_shape_value import speech_text_or_raise
    text = speech_text_or_raise(text)
    errors: dict[str, Any] = {}
    chars: list = []
    try:
        count = len(text)
    except BaseException as exc:  # noqa: BLE001 - TS selects re-raise
        errors["len"] = exc
        count = 0
    if not errors:
        for index in range(count):
            try:
                chars.append(text[index])
            except BaseException as exc:  # noqa: BLE001
                errors["getitem"] = exc
                break
    codes: list = []
    spaces: list = []
    for char in chars:
        if type(char) is str and len(char) == 1:
            codes.append(0 if char.isalnum() else ord(char))
            spaces.append(char.isspace())
        elif type(char) is int:
            # bytes 元素：旧判定 int 永不命中句末符；空白集为
            # bytes.strip 的 ASCII 空白。
            codes.append(0)
            spaces.append(char in (9, 10, 11, 12, 13, 32))
        else:
            codes.append(0)
            spaces.append(False)
    verdict = _judge({
        "phase": "split",
        "error_source": next(iter(errors), None),
        "codes": codes,
        "spaces": spaces,
    })
    if verdict.get("action") == "raise":
        raise errors[verdict["source"]]
    sentences: list = []
    for start, end, keep in verdict["candidates"]:
        piece = text[start:end].strip()
        if keep:
            sentences.append(piece)
    return sentences


#: v1.0 模型文件的中文声音（起名字的 8 个；v1.1-zh 是编号式，见下）。
#: zf=女声，zm=男声。
ZH_VOICES_V10 = (
    "zf_xiaobei", "zf_xiaoni", "zf_xiaoxiao", "zf_xiaoyi",
    "zm_yunjian", "zm_yunxi", "zm_yunxia", "zm_yunyang",
)
#: v1.1-zh 默认声音（女声；实测 voices-v1.1-zh.bin 里第一个女声编号）。
DEFAULT_VOICE = "zf_001"
#: 兼容旧名：torch 版 kokoro 的默认声音仍是 v1.0 的名字。
DEFAULT_VOICE_V10 = "zf_xiaoxiao"

#: 向后兼容：默认声音列表在 v1.1-zh 下由模型文件实测，见 ``tts_status``。
ZH_VOICES = ZH_VOICES_V10

#: 两套 ONNX 模型文件（优先 v1.1-zh，中文更好；都没有时退到 v1.0）。
#: 套表作探针面保留，首套完整选取判定在 TS 核心。
_ONNX_MODEL_SETS = (
    ("kokoro-v1.1-zh.onnx", "voices-v1.1-zh.bin", DEFAULT_VOICE),
    ("kokoro-v1.0.onnx", "voices-v1.0.bin", DEFAULT_VOICE_V10),
)

_KOKORO_HINT = (
    "语音合成还没装好：先装 kokoro-onnx 与 misaki[zh]"
    "（pip install kokoro-onnx \"misaki[zh]\"），再把 Kokoro-82M 的"
    "中文模型文件 kokoro-v1.1-zh.onnx 与 voices-v1.1-zh.bin 下到"
    " <数据目录>/voice/kokoro/（见 docs/voice-ocr-calendar-mobile.md）；"
    "中文发音需要系统 espeak-ng（用户自行安装，不随包分发）。"
)


@dataclass(frozen=True)
class SynthResult:
    wav_bytes: bytes
    sample_rate: int
    voice: str
    engine: str  # "kokoro-onnx" | "kokoro" | "openai-audio"
    #: 本次合成预估成本（USD）。本机引擎恒为 0.0（不花钱）；云端引擎按
    #: 字符计价填实数（见 src/voice/providers.py 的价目表），调用方
    #: （网关响应头 / Bot 工具返回）原样报出，不藏账。
    estimated_cost_usd: float = 0.0
    #: 本次合成的计费字符数（去空白后的文本长度）；本机引擎也填，供
    #: 调用方对账用。
    chars: int = 0

    def __post_init__(self) -> None:
        # speech-check-b: garbage result fields (text wav, container
        # voice, NaN/negative cost, negative chars) used to ride to
        # gateway headers/callers; judge once at construction.
        from src.common.voice_shape_value import synth_fields_or_raise

        fields = synth_fields_or_raise(
            self.wav_bytes, self.sample_rate, self.voice, self.engine,
            self.estimated_cost_usd, self.chars)
        for name, value in zip(
                ("wav_bytes", "sample_rate", "voice", "engine",
                 "estimated_cost_usd", "chars"), fields):
            object.__setattr__(self, name, value)


def kokoro_dir() -> Path:
    return data_dir() / "voice" / "kokoro"


def _detect_onnx_model() -> Optional[tuple]:
    """本机已有的第一套 ONNX 模型：(模型文件, 声音文件, 默认声音)。

    按旧序逐套探针（拼接/is_file 短路序不变），首套完整选取
    判定在 TS 核心；声音名不写死，见 ``tts_status``。
    """
    errors: dict[str, Any] = {}
    facts: list = []
    probed: list = []
    error_at = -1
    try:
        iterator = iter(_ONNX_MODEL_SETS)
    except BaseException as exc:  # noqa: BLE001 - TS selects re-raise
        errors["iter"] = exc
        iterator = iter(())
        error_at = 0
    index = 0
    while not errors:
        try:
            entry = next(iterator)
        except StopIteration:
            break
        except BaseException as exc:  # noqa: BLE001
            errors["next"] = exc
            error_at = index
            break
        fact: dict[str, Any] = {"model": None, "voices": None}
        facts.append(fact)
        try:
            model_name, voices_name, default_voice = entry
        except BaseException as exc:  # noqa: BLE001
            errors["unpack"] = exc
            error_at = index
            break
        try:
            model = kokoro_dir() / model_name
            voices = kokoro_dir() / voices_name
        except BaseException as exc:  # noqa: BLE001
            errors["join"] = exc
            error_at = index
            break
        probed.append((model, voices, default_voice))
        try:
            fact["model"] = bool(model.is_file())
            if fact["model"]:
                fact["voices"] = bool(voices.is_file())
        except BaseException as exc:  # noqa: BLE001
            errors["is_file"] = exc
            error_at = index
            break
        if fact["model"] and fact["voices"]:
            break
        index += 1
    verdict = _judge({
        "phase": "detect",
        "facts": facts,
        "error_source": next(iter(errors), None),
        "error_at": error_at if errors else -1,
    })
    if verdict.get("action") == "raise":
        raise errors[verdict["source"]]
    if verdict.get("action") == "select":
        return probed[verdict["index"]]
    return None


def _voices_in_file(voices_path: Path) -> list:
    """声音文件里真实有的声音名（只读键名，不加载音频数据）。"""
    try:
        import numpy as np

        with np.load(str(voices_path), allow_pickle=False) as data:
            from src.common.voice_shape_value import voice_names_or_empty

            names = sorted(voice_names_or_empty(list(data.files)))
    except Exception:  # noqa: BLE001 - TS selects empty fallback
        verdict = _judge({"phase": "voices_file", "error": True})
        if verdict.get("action") == "empty":
            return []
        raise  # pragma: no cover - core verdict shape guard
    verdict = _judge({"phase": "voices_file", "error": False})
    if verdict.get("action") == "voices":
        return names
    return []  # pragma: no cover - core verdict shape guard


def tts_status() -> dict:
    """语音合成可用状态（给 GET /v1/voice/status 用，不触发下载）。"""
    detected = _detect_onnx_model()
    try:
        import kokoro_onnx  # noqa: F401
        onnx_installed = True
    except Exception:
        onnx_installed = False
    try:
        import kokoro  # noqa: F401
        torch_installed = True
    except Exception:
        torch_installed = False
    errors: dict[str, Any] = {}
    voices: list = []
    voices_present = False
    detected_default: Any = None
    if onnx_installed and detected is not None:
        try:
            voices = _voices_in_file(detected[1])
            voices_present = bool(voices)
            detected_default = detected[2]
        except BaseException as exc:  # noqa: BLE001 - TS selects
            errors["detected"] = exc
    verdict = _judge({
        "phase": "status",
        "error_source": next(iter(errors), None),
        "detected": detected is not None,
        "onnx_installed": onnx_installed,
        "torch_installed": torch_installed,
        "voices_present": voices_present,
    })
    if verdict.get("action") == "raise":
        raise errors[verdict["source"]]
    voice_by_source = {
        "detected": detected_default,
        "v10": DEFAULT_VOICE_V10,
        "default": DEFAULT_VOICE,
    }
    if verdict["voices_source"] == "file":
        voices_zh = voices
    elif verdict["voices_source"] == "detected_default":
        voices_zh = [detected_default]
    elif verdict["voices_source"] == "v10":
        voices_zh = list(ZH_VOICES_V10)
    else:
        voices_zh = []
    return {
        "available": verdict["available"],
        "engine": verdict["engine"],
        "voice": voice_by_source[verdict["voice_source"]],
        "voices_zh": voices_zh,
        "model_dir": str(kokoro_dir()),
        "model_files_present": verdict["model_files_present"],
        "kokoro_onnx_installed": onnx_installed,
        "kokoro_torch_installed": torch_installed,
        "install_hint": _KOKORO_HINT
        if verdict["hint_source"] == "hint" else "",
        "note": verdict["note"],
    }


def _check_text(text: str, voice: str, allowed_voices: list) -> str:
    errors: dict[str, Any] = {}
    clean: Any = ""
    clean_empty = False
    clean_len = 0
    try:
        clean = (text or "").strip()
        clean_empty = not clean
        clean_len = len(clean)
    except BaseException as exc:  # noqa: BLE001 - TS selects re-raise
        errors["clean"] = exc
    limit = MAX_TEXT_CHARS
    params: dict[str, Any] = {
        "phase": "check_text",
        "clean_error": "clean" if "clean" in errors else None,
        "clean_empty": clean_empty,
        "clean_len": clean_len if type(clean_len) is int else 0,
    }
    if "clean" not in errors:
        if type(limit) is int and type(clean_len) is int:
            params["max"] = limit
            params["max_text"] = str(limit)
        else:
            # 非标准上限（monkeypatch 异形）：比较探针留本地，
            # TS 按旧序选裁定（空门先于上限比较错误）。
            try:
                params["local_over"] = bool(clean_len > limit)
            except BaseException as exc:  # noqa: BLE001
                errors["max"] = exc
                params["max_error"] = "max"
            try:
                params["max_text"] = format(limit)
            except BaseException as exc:  # noqa: BLE001
                errors["max_format"] = exc
                params["max_format_error"] = "max_format"
            try:
                params["len_text"] = format(clean_len)
            except BaseException as exc:  # noqa: BLE001
                errors["len_format"] = exc
                params["len_format_error"] = "len_format"
    allowed_truthy = False
    voice_in: Any = None
    voice_str = ""
    join_str = ""
    allowed_count = 0
    if "clean" not in errors:
        try:
            allowed_truthy = bool(allowed_voices)
            if allowed_truthy:
                voice_in = bool(voice in allowed_voices)
        except BaseException as exc:  # noqa: BLE001
            errors["allowed"] = exc
            params["allowed_error"] = "allowed"
        if allowed_truthy and voice_in is False:
            try:
                voice_str = format(voice)
            except BaseException as exc:  # noqa: BLE001
                errors["voice_format"] = exc
                params["voice_format_error"] = "voice_format"
            try:
                join_str = " / ".join(allowed_voices[:12])
            except BaseException as exc:  # noqa: BLE001
                errors["join"] = exc
                params["join_error"] = "join"
            try:
                allowed_count = len(allowed_voices)
            except BaseException as exc:  # noqa: BLE001
                errors["count"] = exc
                params["count_error"] = "count"
    params["allowed_truthy"] = allowed_truthy
    params["voice_in"] = voice_in
    params["allowed_count"] = (
        allowed_count if type(allowed_count) is int
        else int(allowed_count) if isinstance(allowed_count, int)
        else 0)
    verdict = _judge(params)
    action = verdict.get("action")
    if action == "raise":
        raise errors[verdict["source"]]
    if action == "raise_empty":
        raise ValueError(verdict["message"])
    if action == "raise_too_long":
        raise ValueError(
            verdict["prefix"] + verdict["max_text"] + verdict["middle"]
            + verdict["len_text"] + verdict["suffix"])
    if action == "raise_voice":
        raise ValueError(
            verdict["prefix"] + voice_str + verdict["middle"]
            + join_str + verdict["suffix"])
    return clean


def _wav_bytes(samples, sample_rate: int) -> bytes:
    """float32 音频 -> 16-bit PCM wav（唯一实现 wav_codec）。"""
    from .wav_codec import samples_to_wav_bytes

    return samples_to_wav_bytes(samples, sample_rate)


def synthesize_speech(
    text: str, voice: str = DEFAULT_VOICE, speed: float = 1.0
) -> SynthResult:
    """文字 -> wav 字节。引擎/模型缺失时抛 :class:`EngineUnavailableError`。

    ``speed``：语速倍率，0.5–2.0，默认 1.0（正常语速）；超出范围抛
    ValueError。语速在合成时生效（Kokoro 的 speed 参数），不是播
    放时变速，所以音调不变、只是说得快慢不同。语速门与引擎分派
    判定在 TS 核心。
    """
    from src.common.voice_shape_value import (
        speech_text_or_raise, speed_or_raise, voice_name_input_or_raise)
    text = speech_text_or_raise(text)
    voice = voice_name_input_or_raise(voice)
    speed = speed_or_raise(speed)
    errors: dict[str, Any] = {}
    params: dict[str, Any] = {"phase": "speed"}
    speed_str = ""
    if type(speed) in (int, float, bool):
        value = float(speed)
        params["speed_value"] = (
            "nan" if math.isnan(value)
            else "Infinity" if math.isinf(value) and value > 0
            else "-Infinity" if math.isinf(value)
            else repr(value))
        speed_str = format(speed)
    else:
        # 非标准语速：比较探针留本地，TS 选裁定。
        try:
            params["local_in_range"] = bool(0.5 <= speed <= 2.0)
        except BaseException as exc:  # noqa: BLE001
            errors["compare"] = exc
            params["compare_error"] = "compare"
        if params.get("local_in_range") is False:
            try:
                speed_str = format(speed)
            except BaseException as exc:  # noqa: BLE001
                errors["format"] = exc
                params["format_error"] = "format"
    verdict = _judge(params)
    if verdict.get("action") == "raise":
        raise errors[verdict["source"]]
    if verdict.get("action") == "raise_speed":
        raise ValueError(
            verdict["prefix"] + speed_str + verdict["suffix"])
    status = tts_status()
    errors = {}
    is_onnx = False
    is_torch = False
    allowed: Any = None
    try:
        engine = status["engine"]
        is_onnx = bool(engine == "kokoro-onnx")
        if not is_onnx:
            is_torch = bool(engine == "kokoro")
    except BaseException as exc:  # noqa: BLE001 - TS selects re-raise
        errors["engine"] = exc
    if is_onnx and not errors:
        try:
            allowed = status["voices_zh"]
        except BaseException as exc:  # noqa: BLE001
            errors["voices"] = exc
    verdict = _judge({
        "phase": "dispatch",
        "engine_error": "engine" if "engine" in errors else None,
        "voices_error": "voices" if "voices" in errors else None,
        "is_onnx": bool(is_onnx),
        "is_torch": bool(is_torch),
    })
    action = verdict.get("action")
    if action == "raise":
        raise errors[verdict["source"]]
    if action == "onnx":
        clean = _check_text(text, voice, allowed)
        return _synthesize_onnx(clean, voice, speed)
    if action == "torch":
        clean = _check_text(text, voice, list(ZH_VOICES_V10))
        return _synthesize_torch(clean, voice, speed)
    raise EngineUnavailableError(verdict["message"], _KOKORO_HINT)


def _synthesize_onnx(text: str, voice: str, speed: float = 1.0) -> SynthResult:
    from kokoro_onnx import Kokoro

    detected = _detect_onnx_model()
    verdict = _judge({
        "phase": "onnx_detect", "detected": detected is not None})
    if verdict.get("action") == "raise_unavailable":
        raise EngineUnavailableError(verdict["message"], _KOKORO_HINT)
    errors: dict[str, Any] = {}
    model: Any = None
    voices: Any = None
    params: dict[str, Any] = {"phase": "onnx_version"}
    try:
        model, voices, _default = detected
        name = model.name
        if type(name) is str:
            params["model_name"] = name
        else:
            params["local_contains"] = bool("v1.1-zh" in name)
    except BaseException as exc:  # noqa: BLE001 - TS selects re-raise
        errors["version"] = exc
        params["error_source"] = "version"
    verdict = _judge(params)
    if verdict.get("action") == "raise":
        raise errors[verdict["source"]]
    version = verdict["version"]
    # 中文发音走 misaki 的 ZHG2P（注音符号），再把音素直接交给模型：
    # 实测 kokoro-onnx 自带 espeak 路径读中文是错的，misaki ZHG2P +
    # is_phonemes=True 基本正确；misaki 缺失直接报 503、不静默出声。
    try:
        from misaki import zh as misaki_zh

        g2p = misaki_zh.ZHG2P(version=version)
        phonemes, _ = g2p(text)
    except Exception as exc:
        exc_str, format_error = _format_exc(exc)
        verdict = _judge({
            "phase": "misaki_error",
            "format_error": "format" if format_error else None,
        })
        if verdict.get("action") == "raise":
            raise format_error  # noqa: B904 - old surface
        raise EngineUnavailableError(
            verdict["message"], verdict["hint_prefix"] + exc_str,
        ) from exc
    try:
        engine = Kokoro(str(model), str(voices))
        samples, sample_rate = engine.create(
            phonemes, voice=voice, speed=float(speed), lang="cmn",
            is_phonemes=True
        )
    except Exception as exc:
        hint_str, exc_str, verdict, format_error = \
            _engine_error_parts(exc)
        if verdict.get("action") == "raise":
            raise format_error  # noqa: B904 - old f-string error surface
        raise EngineUnavailableError(
            verdict["message"],
            hint_str + verdict["hint_middle"] + exc_str,
        ) from exc
    return SynthResult(
        wav_bytes=_wav_bytes(samples, sample_rate),
        sample_rate=sample_rate_or_default(sample_rate),
        voice=voice, engine="kokoro-onnx",
    )


def _format_exc(exc: BaseException) -> tuple:
    try:
        return format(exc), None
    except BaseException as format_error:  # noqa: BLE001
        return "", format_error


def _engine_error_parts(exc: BaseException) -> tuple:
    # Old hint was an f-string: hint formats before the
    # exception; probe in that order, TS selects the error.
    try:
        hint_str = format(_KOKORO_HINT)
        hint_error = None
    except BaseException as err:  # noqa: BLE001
        hint_str, hint_error = "", err
    exc_str, format_error = _format_exc(exc)
    verdict = _judge({
        "phase": "engine_error",
        "hint_format_error": "hint_format" if hint_error else None,
        "format_error": "format" if format_error else None,
    })
    selected = hint_error if verdict.get("source") == "hint_format" \
        else format_error
    return hint_str, exc_str, verdict, selected


def _synthesize_torch(text: str, voice: str, speed: float = 1.0) -> SynthResult:
    import numpy as np

    from kokoro import KPipeline

    try:
        pipe = KPipeline(lang_code="z")
        chunks = list(pipe(text, voice=voice, speed=float(speed)))
    except Exception as exc:
        hint_str, exc_str, verdict, format_error = \
            _engine_error_parts(exc)
        if verdict.get("action") == "raise":
            raise format_error  # noqa: B904 - old f-string error surface
        raise EngineUnavailableError(
            verdict["message"],
            hint_str + verdict["hint_middle"] + exc_str,
        ) from exc
    errors: dict[str, Any] = {}
    chunks_empty = False
    try:
        chunks_empty = not chunks
    except BaseException as exc:  # noqa: BLE001 - TS selects re-raise
        errors["chunks"] = exc
    verdict = _judge({
        "phase": "torch_finish",
        "error_source": "chunks" if errors else None,
        "chunks_empty": chunks_empty,
    })
    if verdict.get("action") == "raise":
        raise errors[verdict["source"]]
    if verdict.get("action") == "raise_no_audio":
        raise RuntimeError(verdict["message"])
    audio = np.concatenate([np.asarray(c.audio, dtype=np.float32) for c in chunks])
    return SynthResult(
        wav_bytes=_wav_bytes(audio, verdict["sample_rate"]),
        sample_rate=verdict["sample_rate"], voice=voice,
        engine=verdict["engine"],
    )
