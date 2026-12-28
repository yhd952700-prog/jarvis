"""音频面形状判定唯一权威（audio-check 2026-12-26，续批 b）。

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

续批 b 残留：evil 数值子类 __float__ 造时长、巨 int float()
崩、secret/bidi/surrogate/巨型文本与路径骑行进库与面板、
evil PathLike __fspath__ 造路径、evil 容器/数组钩子造样本、
存量坏行与篡改 verdict 原样回填。现全 exact 类型、有界、
secret 形拒绝（委托 session_value 扫描，无第二份），读面
清洗不回写不删存量坏行。
"""
from __future__ import annotations

import math
import os
import pathlib
import stat
import unicodedata
from pathlib import Path
from typing import Any

#: ID3 标签有界读上限：data_bytes 以 JSON 数字列表过 IPC
#: （1MB 体上限，每字节至多 4 字符），200KB 标签稳在限内；
#: 超限标签的尾部帧按 TS「截断帧不赋值」口径不赋值。
MAX_ID3_TAG_BYTES = 200_000

#: 曲目时长上限（一年秒数）：有限非负之外再封顶，防天文数字。
MAX_TRACK_DURATION_SECONDS = 31_536_000.0
#: 无显式上限时长的绝对封顶（元数据/MIDI）：防 1e308 骑行。
MAX_AUDIO_DURATION_SECONDS = 1e15
#: 音频文本（标题/艺人/专辑/歌单名/版权备注）有界上限。
MAX_AUDIO_TEXT_CHARS = 10_000
#: 身份文本（space/playlist/track id、format）有界上限。
MAX_AUDIO_ID_CHARS = 256
#: 音频/歌单文件路径有界上限。
MAX_AUDIO_PATH_CHARS = 4096
#: wav 样本数上限（16kHz 约 52 分钟）：防无界物化/编码。
MAX_WAV_SAMPLES = 50_000_000
#: 歌单位置上限：篡改 verdict/存量 position 不造天文位置。
MAX_PLAYLIST_POSITION = 10_000_000


def _bad_text(text: str) -> bool:
    """Secret-shaped / bidi / surrogate / control never rides."""
    from src.common.session_value import secret_shaped_text

    if secret_shaped_text(text):
        return True
    return any(
        unicodedata.category(c) in ("Cf", "Cs")
        or (ord(c) < 0x20 and c not in "\n\t")
        or ord(c) == 0x7F
        for c in text)


def _judged_cap(cap: Any, ceiling: int) -> int | None:
    if type(cap) is not int or not 1 <= cap <= ceiling:
        return None
    return cap


def audio_text_or_raise(
        value: Any, field: str,
        max_chars: int = MAX_AUDIO_TEXT_CHARS) -> str:
    """有界真文本才过；None 读空串（旧空门语义保留给 TS 裁定）。

    Exact str only: evil subclasses, secret-shaped, bidi,
    surrogate, control and huge text never ride into the
    playlist DB or metadata faces (audio-check-b).
    """
    cap = _judged_cap(max_chars, 100_000)
    if cap is None:
        raise ValueError(f"{field} must be text")
    if value is None:
        return ""
    if type(value) is not str or len(value) > cap \
            or _bad_text(value):
        raise ValueError(f"{field} must be text")
    return value


def audio_id_or_raise(value: Any, field: str) -> str:
    """Non-empty bounded identity text (direct construction)."""
    text = audio_text_or_raise(value, field, MAX_AUDIO_ID_CHARS)
    if not text.strip():
        raise ValueError(f"{field} must be text")
    return text


def audio_text_read_clean(
        value: Any, max_chars: int = MAX_AUDIO_TEXT_CHARS) -> str:
    """存量/裁定读面清洗：垃圾/secret/bidi 读空，巨型截断。

    Never rewrites or deletes stock rows; descriptive fields
    only -- identity fields use audio_id_read_clean.
    """
    cap = _judged_cap(max_chars, 100_000)
    if cap is None or type(value) is not str \
            or len(value) > MAX_ID3_TAG_BYTES:
        return ""
    if _bad_text(value):
        return ""
    return value[:cap]


def audio_id_read_clean(value: Any) -> str | None:
    """存量身份读面清洗：垃圾身份读 None（调用方跳过该行）。"""
    if type(value) is not str or not value.strip() \
            or len(value) > MAX_AUDIO_ID_CHARS \
            or _bad_text(value):
        return None
    return value


def audio_duration_or_none(
        value: Any,
        max_seconds: float | None = MAX_TRACK_DURATION_SECONDS,
) -> float | None:
    """时长：None 保留，exact 有限非负真数字（可封顶）才过。

    Evil numeric subclasses fabricated durations through
    __float__ and giant ints crashed float() with
    OverflowError instead of a judged refusal (b).
    """
    if value is None:
        return None
    if max_seconds is None:
        cap = MAX_AUDIO_DURATION_SECONDS
    elif type(max_seconds) in (int, float) \
            and math.isfinite(float(max_seconds)) \
            and 0 < float(max_seconds) <= MAX_AUDIO_DURATION_SECONDS:
        cap = float(max_seconds)
    else:
        raise ValueError("duration_seconds out of range")
    if type(value) not in (int, float):
        raise ValueError("duration_seconds must be a number")
    if type(value) is int and not 0 <= value <= cap:
        raise ValueError("duration_seconds out of range")
    seconds = float(value)
    if not math.isfinite(seconds) or seconds < 0 or seconds > cap:
        raise ValueError("duration_seconds out of range")
    return seconds


def audio_duration_read_clean(value: Any) -> float | None:
    """存量坏行读面清洗：垃圾时长读 None，不回写（删数据待批）。"""
    try:
        return audio_duration_or_none(value)
    except ValueError:
        return None


def audio_positive_int_or_none(
        value: Any, field: str,
        max_value: int = 10_000_000) -> int | None:
    cap = _judged_cap(max_value, 100_000_000)
    if value is None:
        return None
    if cap is None or type(value) is not int \
            or not 0 < value <= cap:
        raise ValueError(f"{field} must be a positive integer")
    return value


def audio_path_or_raise(value: Any) -> Path:
    """Exact str / exact Path only, bounded, no secret/bidi.

    Evil PathLike __fspath__ fabricated arbitrary paths and
    secret/huge/NUL paths rode into decoders and stores (b).
    A caller-supplied symlink to a regular file stays the
    caller's own file; only the shape is judged here.
    """
    if type(value) is str:
        raw = value
    elif type(value) in (pathlib.PosixPath, pathlib.WindowsPath):
        raw = os.fspath(value)
    else:
        raise ValueError("audio path must be a filesystem path")
    if type(raw) is not str or not raw \
            or len(raw) > MAX_AUDIO_PATH_CHARS or _bad_text(raw):
        raise ValueError("audio path must be a filesystem path")
    return Path(raw)


def wav_samples_or_raise(samples: Any) -> Any:
    """一维真数字样本才过；二维/标量/None/bool/str/object 拒绝。

    Exact list/tuple snapshot or exact numpy ndarray only:
    evil containers/ndim/dtype hooks fabricated samples,
    evil float items fabricated values and giant int items
    crashed the float32 conversion (b).  Numeric cleaning
    (NaN silence, Inf clip) stays with wav_codec.
    """
    if type(samples) in (list, tuple):
        if len(samples) > MAX_WAV_SAMPLES:
            raise ValueError(
                "samples must be a one-dimensional number list")
        out = list(samples)
        for item in out:
            if type(item) not in (int, float) \
                    or (type(item) is int
                        and not -1_000_000_000 <= item
                        <= 1_000_000_000):
                raise ValueError(
                    "samples must be a one-dimensional number list")
        return out
    if type(samples).__module__ == "numpy" \
            and type(samples).__name__ == "ndarray":
        if samples.ndim != 1 or samples.size > MAX_WAV_SAMPLES \
                or samples.dtype.kind not in "fiu":
            raise ValueError(
                "samples must be a one-dimensional number list")
        return samples
    raise ValueError("samples must be a one-dimensional number list")


def audio_verdict_or_raise(value: Any) -> dict:
    """TS verdict refill shape: exact dict only, hooks never run."""
    if type(value) is not dict:
        raise ValueError("audio verdict shape refused")
    return value


def audio_action_or_raise(value: Any, allowed: Any) -> str:
    """Verdict action: exact str in the emitted set only."""
    if type(value) is str and type(allowed) in (tuple, frozenset) \
            and value in allowed:
        return value
    raise ValueError("audio verdict action refused")


def audio_position_or_raise(value: Any) -> int:
    """Playlist position refill: exact bounded int only."""
    if type(value) is int and 0 <= value <= MAX_PLAYLIST_POSITION:
        return value
    raise ValueError("playlist position refused")


def audio_duration_text_or_none(value: Any) -> float | None:
    """WAV duration_text refill: None or bounded finite text."""
    if value is None:
        return None
    if type(value) is not str or not value or len(value) > 64:
        raise ValueError("audio duration verdict refused")
    try:
        seconds = float(value)
    except ValueError:
        raise ValueError("audio duration verdict refused") from None
    if not math.isfinite(seconds) or seconds < 0 \
            or seconds > MAX_AUDIO_DURATION_SECONDS:
        raise ValueError("audio duration verdict refused")
    return seconds


def read_id3_tag_bytes(path: Path) -> bytes:
    """只读 ID3v2 头 + 声明标签（有界）；无标签只读头 10 字节。

    TS 核只走标签帧、音频帧不读；有界读与全量读裁定等价
    （标签超上限时尾帧截断不赋值，同 TS 截断口径）。Exact
    judged path and regular files only: evil PathLike read
    arbitrary files, directories leaked IsADirectoryError
    and a FIFO would block the open forever (b).
    """
    judged = audio_path_or_raise(path)
    flags = os.O_RDONLY | getattr(os, "O_NONBLOCK", 0)
    try:
        fd = os.open(judged, flags)
    except OSError as exc:
        raise ValueError("audio file is not readable") from exc
    try:
        if not stat.S_ISREG(os.fstat(fd).st_mode):
            raise ValueError("audio file is not readable")
        with os.fdopen(fd, "rb") as fh:
            fd = -1
            head = fh.read(10)
            if len(head) < 10 or head[:3] != b"ID3":
                return head
            size = 0
            for byte in head[6:10]:
                size = (size << 7) | (byte & 0x7F)
            want = min(size, MAX_ID3_TAG_BYTES - 10)
            return head + fh.read(want)
    finally:
        if fd >= 0:
            os.close(fd)
