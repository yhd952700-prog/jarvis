"""语音残留面形状判定唯一权威（voice-check 2026-12-26）。

只判形状，不判业务：声纹 principal 须真文本（容器原
AttributeError 漏出）、注册 clips 须 (样本, 文件名) 二元组
列表且样本一维有限真数字（裸串原逐字拆/解包报错、二维原误报
太短、NaN 原进特征提取）、标定相似度须列表（None 原 TypeError
崩、裸串原逐字读）、解码文件名/数据须真路径/真字节（容器原
TypeError 漏出）、说话人轮次/字幕段的文本/时间/说话人编号须
真形状（容器文本原 repr 进字幕、bool/float/负数说话人原变错
标签、bool/字符串时间原强转）。清洗/排序/重叠/阈值等业务判定
仍归 TS 核与各模块，本模块不复制；样本一维判定委托
audio_value 唯一权威。
"""
from __future__ import annotations

import math
import os
from collections.abc import Mapping as _Mapping
from typing import Any

from src.common.audio_value import audio_path_or_raise, wav_samples_or_raise
from src.common.failure_value import (
    failure_multiline_text_or_empty,
    failure_space_or_none,
    failure_text_or_empty,
)
from src.common.restart_value import judged_flag

#: 注册句数上限：建议 2-3 句，超量只会堆内存提特征。
MAX_ENROLL_CLIPS = 10
#: 说话人编号上限：分离人数远低于此，防天文编号进标签。
MAX_SPEAKER_INDEX = 10_000


def principal_or_empty(value: Any) -> str:
    """真文本 principal 去空白；垃圾读空（走既有未登录/未注册门）。"""
    return value.strip() if type(value) is str else ""


def similarities_or_empty(value: Any) -> list:
    """标定相似度只认 list/tuple；裸串/dict/None 读空不逐字拆。"""
    return list(value) if isinstance(value, (list, tuple)) else []


def enroll_clips_or_raise(clips: Any) -> list:
    """注册 clips 形状：二元组列表、样本一维有限、文件名真文本。"""
    if not isinstance(clips, (list, tuple)) or isinstance(
            clips, (str, bytes)):
        raise ValueError("注册录音格式不对，请重新录 2-3 句再试。")
    if len(clips) > MAX_ENROLL_CLIPS:
        raise ValueError("注册录音太多了，录 2-3 句就够，请减少后重试。")
    out = []
    for clip in clips:
        if not isinstance(clip, (list, tuple)) or len(clip) != 2:
            raise ValueError("注册录音格式不对，请重新录 2-3 句再试。")
        samples, filename = clip
        wav_samples_or_raise(samples)
        for item in samples:
            if not math.isfinite(float(item)):
                raise ValueError(
                    "有一句录音数据不对（不是正常声音），请重新录一段。")
        if filename is not None and type(filename) is not str:
            raise ValueError("注册录音格式不对，请重新录 2-3 句再试。")
        out.append((samples, filename))
    return out


def recording_bytes_or_raise(data: Any) -> bytes:
    """录音数据须真字节；字符串/容器人话拒绝不进解码器。"""
    if isinstance(data, (bytes, bytearray, memoryview)):
        return bytes(data)
    raise ValueError("这段录音读不出来（格式不对或文件坏了），请重新录一段。")


def recording_filename_or_default(value: Any) -> str:
    """录音文件名须真文本/路径；空读默认名，容器人话拒绝。"""
    if value is None or value == "":
        return "recording.wav"
    if isinstance(value, (str, os.PathLike)):
        raw = os.fspath(value)
        if type(raw) is str and raw:
            return raw
    raise ValueError("录音文件名不对，请重新录一段再发。")


def speaker_index_or_none(value: Any) -> int | None:
    """说话人编号：真整数 0..上限；bool/float/容器/负数读未知。"""
    if type(value) is int and 0 <= value <= MAX_SPEAKER_INDEX:
        return value
    return None


def turn_bounds_or_raise(start: Any, end: Any) -> tuple:
    """轮次时间：有限真数字且 0 <= start < end。"""
    for value in (start, end):
        # Exact numeric (subtitle-check-b): evil float __float__
        # fabricated turn bounds past this judgement.
        if type(value) not in (int, float) \
                or not math.isfinite(float(value)):
            raise ValueError("说话人轮次时间不对。")
    start_f, end_f = float(start), float(end)
    if not 0 <= start_f < end_f:
        raise ValueError("说话人轮次时间不对。")
    return start_f, end_f


def _safe_attr(seg: Any, field: str) -> Any:
    try:
        return getattr(seg, field, None)
    except Exception:  # exploding attribute reads as missing
        return None


def segment_shape_or_raise(seg: Any) -> None:
    """字幕/转写段形状：文本真文本、时间真数字、说话人真编号。

    空文本段由调用方先跳过（不验时间，旧口径）；本判定只在
    文本在位时调用。时间合法性（0 <= start < end）仍归 TS 核。
    """
    text = _safe_attr(seg, "text")
    if type(text) is not str:
        raise ValueError("字幕段文本不对。")
    for field in ("start", "end"):
        value = _safe_attr(seg, field)
        if type(value) not in (int, float):
            raise ValueError("字幕段时间不对。")
    speaker = _safe_attr(seg, "speaker")
    if speaker is not None and speaker_index_or_none(speaker) is None:
        raise ValueError("字幕段说话人编号不对。")


def segments_container_or_raise(segments: Any) -> list:
    """段容器只认 list/tuple/None；裸串/dict 不逐字/逐键读。"""
    if segments is None:
        return []
    # Exact container (subtitle-check-b): evil list __iter__
    # fabricated segments / materialised unbounded before caps.
    if type(segments) in (list, tuple):
        return list(segments)
    raise ValueError("字幕段格式不对。")


def wake_text_or_empty(value: Any) -> str:
    """唤醒识别文本须真文本；容器/数字读空不崩不骑行。"""
    return value if type(value) is str else ""


def listening_flag(value: Any) -> bool:
    """常驻监听开关只认真 True；"false"/容器绝不假开监听。"""
    return judged_flag(value)


def source_label_or_default(value: Any) -> str:
    """唤醒事件来源须有界真文本；垃圾读 mic 不骑行进面板。"""
    if type(value) is str and value.strip():
        return value.strip()[:64]
    return "mic"


def samples_or_none(value: Any) -> Any:
    """唤醒采样须一维真数字（委托 audio_value）；垃圾读 None。"""
    try:
        return wav_samples_or_raise(value)
    except (ValueError, TypeError):
        return None


def voice_path_or_none(value: Any):
    """语音文件路径须真路径；容器/数字读 None 不崩不回吐。"""
    if value is None or value == "":
        return None
    try:
        return audio_path_or_raise(value)
    except (ValueError, TypeError):
        return None


def bounded_text_or_empty(value: Any, cap: int = 256) -> str:
    """结果面文本（音色/引擎/语言）须有界真文本；垃圾读空。"""
    return value.strip()[:cap] if type(value) is str else ""


def sample_rate_or_zero(value: Any) -> int:
    """结果采样率须真整数有界；垃圾读 0 不骑行。"""
    if type(value) is int and 0 < value <= 768_000:
        return value
    return 0


def cost_or_zero(value: Any) -> float:
    """预估成本须有限非负真数字；垃圾读 0.0。"""
    if type(value) is bool or not isinstance(value, (int, float)):
        return 0.0
    number = float(value)
    return number if math.isfinite(number) and number >= 0 else 0.0


# --- gateway voice residual (voice-check-c 2026-12-27) ---
# HTTP 面结果/状态形状：容器 space 原 str() repr 进 membership
# 校验、篡改 pipeline/settings 崩 status 或 "false" 假 ready、
# 篡改转写/翻译结果容器骑行、合成头 CRLF/容器崩与 NaN 成本、
# 预算异常篡改字段原样回吐、字幕段容器文本崩、分离轮次
# unhashable speaker 崩、深状态非映射崩、轮次计时 bool/NaN
# 强转存入。判定委托 failure_value/voice_value，不另立副本。
def gateway_space_or_none(value: Any) -> str | None:
    """Space 归属：空/global 读未绑 ""，有界单 token 原样，
    容器/巨型/带空白读 None（调用方中性 404，不泄漏）。"""
    if value is None or value == "" or value == "global":
        return ""
    return failure_space_or_none(value)


def result_text_or_empty(value: Any) -> str:
    """转写/翻译正文须有界真文本（可多行）；容器读空。"""
    return failure_multiline_text_or_empty(value, 20000)


def label_or_empty(value: Any) -> str:
    """语言/引擎/模型/档位标签须有界单行真文本；垃圾读空。"""
    return failure_text_or_empty(value, 256)


def header_label_or_unknown(value: Any) -> str:
    """响应头标签须有界单行（防 CRLF 注入）；垃圾读 unknown。"""
    return failure_text_or_empty(value, 128) or "unknown"


def chars_or_zero(value: Any) -> int:
    """字数须真整数有界；bool/容器/负数读 0。"""
    if type(value) is int and 0 <= value <= 10_000_000:
        return value
    return 0


def error_text_or_neutral(value: Any, neutral: str) -> str:
    """引擎人话错误只认有界单行真文本；巨型/多行读中性句。"""
    return failure_text_or_empty(value, 500) or neutral


def providers_or_empty(value: Any) -> dict:
    """provider 表只认映射且值有界真文本；篡改行丢弃。"""
    if not isinstance(value, _Mapping):
        return {}
    out = {}
    for key, item in value.items():
        label = failure_text_or_empty(key, 64)
        provider = failure_text_or_empty(item, 64)
        if label and provider:
            out[label] = provider
    return out


def status_section_or_empty(value: Any) -> dict:
    """状态分节只认映射；非映射读空节不崩不骑行。"""
    return dict(value) if isinstance(value, _Mapping) else {}


def interrupt_ms_or_default(value: Any, default: int) -> int:
    """打断阈值须真整数有界；篡改读默认不骑行。"""
    if type(value) is int and 0 <= value <= 60_000:
        return value
    return default


# --- engine entry residual (voice-check-d 2026-12-27) ---
# 合成/转写引擎入口：容器文本原 AttributeError/KeyError 崩、
# 容器音色 repr（含 secret）进报错、字符串语速 TypeError、
# 语速 repr 回吐、字符串录音直达引擎、容器文件名/语言崩。
# 入口先判定 fail-closed 中性报错，垃圾零触达引擎/云端。
def speech_text_or_raise(value: Any) -> str:
    """合成/切句文本须真文本有界；容器/数字人话拒绝不回吐。"""
    if type(value) is str and len(value) <= 200_000:
        return value
    raise ValueError("要读的文字不对，请给我一段文字再试。")


def voice_name_input_or_raise(value: Any) -> str:
    """音色须真文本（空串走默认/可选判定）；容器不回吐。"""
    if type(value) is str and len(value) <= 128:
        return value
    raise ValueError("音色不对，请换一个音色再试。")


def speed_or_raise(value: Any) -> float:
    """语速委托 ratio_value 唯一权威；垃圾中性拒绝不回吐。"""
    from src.common.ratio_value import bounded_ratio

    speed = bounded_ratio(value, low=0.5, high=2.0)
    if speed is None:
        raise ValueError("语速只能是 0.5–2.0 倍。")
    return speed


def language_input_or_raise(value: Any) -> str:
    """转写语言须真文本/空；容器人话拒绝不进引擎。"""
    if value is None or value == "":
        return "zh"
    if type(value) is str and len(value) <= 32:
        return value
    raise ValueError("转写语言不对，请换一种语言再试。")


def timing_input_or_none(value: Any) -> float | None:
    """轮次计时输入委托 voice_value 唯一权威；bool/NaN 读无。"""
    if type(value) is bool or not isinstance(value, (int, float)):
        return None
    from src.common.voice_value import timing_ms_or_none

    return timing_ms_or_none(value)


# --- speech synthesis residual (speech-check-b 2026-12-27) ---
# 云端合成预算/结果/台账：负预估原绕成本上限、容器/NaN 预估
# 崩判定、容器模型 AttributeError、预算异常垃圾 format 崩且
# 模型原样回吐、SynthResult 垃圾照收、台账控制符 Space 拖垮
# 状态、垃圾 now 崩状态/记账、云端非字节音频照记账照返回。
MAX_SYNTH_WAV_BYTES = 64 * 1024 * 1024


def budget_estimate_or_raise(value: Any) -> float:
    """预估成本须有限非负真数字；负数绝不抵已花绕上限。"""
    if type(value) is bool or not isinstance(value, (int, float)):
        raise ValueError("语音合成预估成本不对，本次未调用。")
    number = float(value)
    if not math.isfinite(number) or number < 0:
        raise ValueError("语音合成预估成本不对，本次未调用。")
    return number


def moment_or_none(value: Any):
    """时刻须真 datetime；垃圾读 None（调用方用当前时刻）。"""
    from datetime import datetime

    return value if isinstance(value, datetime) else None


def evaluations_or_empty(value: Any) -> dict:
    """预算判定视图只认映射的标量叶子；容器/secret 行丢弃。"""
    if not isinstance(value, _Mapping):
        return {}
    out = {}
    for key, item in value.items():
        label = failure_text_or_empty(key, 64)
        if not label or not isinstance(item, _Mapping):
            continue
        clean = {}
        for sub_key, sub in item.items():
            sub_label = failure_text_or_empty(sub_key, 64)
            if not sub_label:
                continue
            if type(sub) is bool or sub is None:
                clean[sub_label] = sub
            elif type(sub) is int and abs(sub) <= 10**15:
                clean[sub_label] = sub
            elif isinstance(sub, float) and math.isfinite(sub):
                clean[sub_label] = sub
            elif sub_label in ("source", "status", "window_kind",
                               "scope_type", "severity", "action"):
                text = failure_text_or_empty(sub, 64)
                if text:
                    clean[sub_label] = text
        out[label] = clean
    return out


def synth_wav_or_raise(value: Any) -> bytes:
    """合成音频须真字节非空有界；文本/容器不冒充 wav。"""
    if isinstance(value, (bytes, bytearray, memoryview)):
        raw = bytes(value)
        if 0 < len(raw) <= MAX_SYNTH_WAV_BYTES:
            return raw
    raise ValueError("语音合成返回的音频不对，本次未采用。")


def synth_fields_or_raise(wav_bytes: Any, sample_rate: Any,
                          voice: Any, engine: Any,
                          estimated_cost_usd: Any, chars: Any) -> tuple:
    """SynthResult 全字段判定，返回规范化六元组。"""
    rate = sample_rate_or_zero(sample_rate)
    voice_label = label_or_empty(voice)
    engine_label = label_or_empty(engine)
    if not rate or not voice_label or not engine_label:
        raise ValueError("语音合成结果不对，本次未采用。")
    if type(chars) is not int or not 0 <= chars <= 10_000_000:
        raise ValueError("语音合成结果不对，本次未采用。")
    return (synth_wav_or_raise(wav_bytes), rate, voice_label,
            engine_label, budget_estimate_or_raise(estimated_cost_usd),
            chars)


def voice_names_or_empty(value: Any) -> list:
    """模型文件声音名只认有界真文本列表；坏名丢弃不骑行。"""
    if not isinstance(value, (list, tuple)):
        return []
    out = []
    for item in value[:512]:
        label = label_or_empty(item)
        if label:
            out.append(label)
    return out
