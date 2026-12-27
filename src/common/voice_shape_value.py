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
from typing import Any

from src.common.audio_value import audio_path_or_raise, wav_samples_or_raise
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
        if type(value) is bool or not isinstance(value, (int, float)) \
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
        if type(value) is bool or not isinstance(value, (int, float)):
            raise ValueError("字幕段时间不对。")
    speaker = _safe_attr(seg, "speaker")
    if speaker is not None and speaker_index_or_none(speaker) is None:
        raise ValueError("字幕段说话人编号不对。")


def segments_container_or_raise(segments: Any) -> list:
    """段容器只认 list/tuple/None；裸串/dict 不逐字/逐键读。"""
    if segments is None:
        return []
    if isinstance(segments, (list, tuple)):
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
