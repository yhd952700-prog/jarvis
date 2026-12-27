"""音频面形状判定唯一权威（audio-check 2026-12-26）。

只判形状，不判业务：wav 样本须一维真数字（二维立体声原静默
交织成单声道、None/标量原变一帧、bool/str/object 原漏 numpy
报错）；歌单文本/身份须真文本（容器原 AttributeError/sqlite
ProgrammingError 漏出）；曲目时长须有限非负真数字（NaN/inf/
负/字符串/bool 原照存，NaN 落库变 NULL 与返回不一致）；音频
元数据路径须真路径（容器原 TypeError 漏出），MP3 只读 ID3
标签头有界字节（原全文件 read_bytes + IPC 列表，大文件必超
1MB IPC 上限报 sidecar 不可用且全量入内存）。判定类业务
（扩展名分派/ID3 帧选取/歌单 Space 门/位置）仍归 TS 核，
本模块不复制。
"""
from __future__ import annotations

import math
import os
from pathlib import Path
from typing import Any

#: ID3 标签有界读上限：data_bytes 以 JSON 数字列表过 IPC
#: （1MB 体上限，每字节至多 4 字符），200KB 标签稳在限内；
#: 超限标签的尾部帧按 TS「截断帧不赋值」口径不赋值。
MAX_ID3_TAG_BYTES = 200_000

#: 曲目时长上限（一年秒数）：有限非负之外再封顶，防天文数字。
MAX_TRACK_DURATION_SECONDS = 31_536_000.0


def audio_text_or_raise(value: Any, field: str) -> str:
    """真文本才过；None 读空串（旧空门语义保留给 TS 裁定）。"""
    if value is None:
        return ""
    if type(value) is not str:
        raise ValueError(f"{field} must be text")
    return value


def audio_duration_or_none(
        value: Any,
        max_seconds: float | None = MAX_TRACK_DURATION_SECONDS,
) -> float | None:
    """时长：None 保留，真数字有限非负（可封顶），其余拒绝。"""
    if value is None:
        return None
    if type(value) is bool or not isinstance(value, (int, float)):
        raise ValueError("duration_seconds must be a number")
    seconds = float(value)
    if not math.isfinite(seconds) or seconds < 0 \
            or (max_seconds is not None and seconds > max_seconds):
        raise ValueError("duration_seconds out of range")
    return seconds


def audio_duration_read_clean(value: Any) -> float | None:
    """存量坏行读面清洗：垃圾时长读 None，不回写（删数据待批）。"""
    try:
        return audio_duration_or_none(value)
    except ValueError:
        return None


def audio_positive_int_or_none(value: Any, field: str) -> int | None:
    if value is None:
        return None
    if type(value) is not int or value <= 0:
        raise ValueError(f"{field} must be a positive integer")
    return value


def audio_path_or_raise(value: Any) -> Path:
    """真路径（str / PathLike[str]）才过，容器/bytes/数字拒绝。"""
    if isinstance(value, (str, os.PathLike)):
        raw = os.fspath(value)
        if type(raw) is str:
            return Path(raw)
    raise ValueError("audio path must be a filesystem path")


def wav_samples_or_raise(samples: Any) -> Any:
    """一维真数字样本才过；二维/标量/None/bool/str/object 拒绝。

    返回原对象（numpy 数组或 list/tuple），数值清洗（NaN 静音、
    Inf 削波）仍归 wav_codec 数据面。
    """
    if samples is None or isinstance(
            samples, (str, bytes, bytearray, dict)):
        raise ValueError("samples must be a one-dimensional number list")
    ndim = getattr(samples, "ndim", None)
    dtype = getattr(samples, "dtype", None)
    if ndim is not None and dtype is not None:
        if ndim != 1 or getattr(dtype, "kind", "") not in "fiu":
            raise ValueError(
                "samples must be a one-dimensional number list")
        return samples
    if isinstance(samples, (list, tuple)):
        for item in samples:
            if type(item) is bool \
                    or not isinstance(item, (int, float)):
                raise ValueError(
                    "samples must be a one-dimensional number list")
        return samples
    raise ValueError("samples must be a one-dimensional number list")


def read_id3_tag_bytes(path: Path) -> bytes:
    """只读 ID3v2 头 + 声明标签（有界）；无标签只读头 10 字节。

    TS 核只走标签帧、音频帧不读；有界读与全量读裁定等价
    （标签超上限时尾帧截断不赋值，同 TS 截断口径）。
    """
    with open(path, "rb") as fh:
        head = fh.read(10)
        if len(head) < 10 or head[:3] != b"ID3":
            return head
        size = 0
        for byte in head[6:10]:
            size = (size << 7) | (byte & 0x7F)
        want = min(size, MAX_ID3_TAG_BYTES - 10)
        return head + fh.read(want)
