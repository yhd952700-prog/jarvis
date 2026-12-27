"""本地音频文件元数据只读解析：WAV（stdlib wave）+ MP3 ID3v2 文本帧。

成熟候选 mutagen（GPL-2.0-or-later）/ eyeD3（GPL-3.0）许可与本仓
专有包分发冲突，不嵌入；music-metadata（JS, MIT）是前端侧候选，
界面排队单一负责人，本切片不碰界面。FLAC/MP4/Ogg 等格式需要时
再按登记评估，不在此手写第二套全格式标签库——本模块只覆盖
确定性、无歧义的两种只读解析，未知格式 fail-closed。

双引擎（dual285 A）：判定（扩展名分派与缺失/不支持拒绝、WAV
wave.Error/EOFError 映射与时长 frames/rate、MP3 ID3v2.3/v2.4
syncsafe 标签/帧长、padding 终止、TIT2/TPE1/TALB 文本帧选取
与四编码解码 strip、截断帧不赋值）唯一权威是
sidecar/src/audio-metadata-judgement.ts（IPC music.metadata，
global_legacy 信封）；本模块只探针提取 typed facts（Path/
is_file/小写后缀、stdlib wave getter 值与错误种、文件字节）
并按裁定回填 ValueError/TypeError/OverflowError/
ZeroDivisionError 原文案，Python 旧判定已删。核不可用即
fail-closed，不伪造裁定。
"""

from __future__ import annotations

import wave
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from src.common.audio_value import (
    audio_duration_or_none,
    audio_path_or_raise,
    audio_positive_int_or_none,
    audio_text_or_raise,
    read_id3_tag_bytes,
)


@dataclass
class AudioMetadata:
    format: str
    title: str = ""
    artist: str = ""
    album: str = ""
    duration_seconds: float | None = None
    channels: int | None = None
    sample_rate: int | None = None

    def __post_init__(self) -> None:
        # Direct-construction garbage judged by audio_value
        # (audio-check 2026-12-26); parsed values already fit.
        self.format = audio_text_or_raise(self.format, "format")
        self.title = audio_text_or_raise(self.title, "title")
        self.artist = audio_text_or_raise(self.artist, "artist")
        self.album = audio_text_or_raise(self.album, "album")
        self.duration_seconds = audio_duration_or_none(
            self.duration_seconds, max_seconds=None)
        self.channels = audio_positive_int_or_none(
            self.channels, "channels")
        self.sample_rate = audio_positive_int_or_none(
            self.sample_rate, "sample_rate")


def _judge(method: str, params: dict[str, Any]) -> dict[str, Any]:
    from src.dual_engine.audio_metadata_judgement import (
        GLOBAL_SPACE,
        AudioMetadataRefusalError,
        judge,
    )

    try:
        return judge(method, GLOBAL_SPACE, params)
    except AudioMetadataRefusalError as exc:
        raise _refill_error(exc, params) from None


def _refill_error(exc: Any, params: dict[str, Any]) -> Exception:
    reason = exc.reason
    verdict = dict(exc.params)
    if reason == "unsupported_major":
        major = verdict.get("major")
        if major is None:
            tail = str(exc).rsplit("major=", 1)
            if len(tail) == 2 and tail[1].isdigit():
                major = int(tail[1])
        return ValueError(f"unsupported ID3v2.{major} tag")
    if reason == "type_error_div":
        return TypeError(
            "unsupported operand type(s) for /: "
            f"'{params['frames']['type_name']}' and "
            f"'{params['rate']['type_name']}'")
    if reason == "overflow_convert":
        return OverflowError("int too large to convert to float")
    if reason == "overflow_division":
        return OverflowError(
            "integer division result too large for a float")
    if reason == "zero_division_float":
        return ZeroDivisionError("float division by zero")
    if reason == "zero_division":
        return ZeroDivisionError("division by zero")
    from src.dual_engine.audio_metadata_judgement import (
        AudioMetadataRefusalError,
    )

    return AudioMetadataRefusalError(
        reason, f"audio metadata core refused: {reason}", verdict)


def _num_fact(value: Any) -> dict[str, Any]:
    if isinstance(value, bool):
        return {"kind": "bool", "text": hex(int(value)),
                "type_name": type(value).__name__}
    if isinstance(value, int):
        return {"kind": "int", "text": hex(value),
                "type_name": type(value).__name__}
    if isinstance(value, float):
        return {"kind": "float", "text": float.__repr__(value),
                "type_name": type(value).__name__}
    if isinstance(value, str):
        return {"kind": "str", "type_name": type(value).__name__}
    if value is None:
        return {"kind": "none", "type_name": "NoneType"}
    return {"kind": "other", "type_name": type(value).__name__}


def _parse_wav(path: Path) -> AudioMetadata:
    try:
        with wave.open(str(path), "rb") as wf:
            frames = wf.getnframes()
            rate = wf.getframerate()
            verdict = _judge("wav_duration", {
                "frames": _num_fact(frames),
                "rate": _num_fact(rate),
                "rate_truthy": bool(rate),
            })
            channels = wf.getnchannels()
            _judge("wav_final", {"channels": _num_fact(channels)})
            duration_text = verdict["duration_text"]
            return AudioMetadata(
                format="wav",
                duration_seconds=(
                    None if duration_text is None
                    else float(duration_text)),
                channels=channels,
                sample_rate=rate,
            )
    except (wave.Error, EOFError) as exc:
        _judge("wav_error", {
            "error_kind": (
                "eof_error" if isinstance(exc, EOFError)
                else "wave_error"),
        })
        raise ValueError(
            f"not a readable WAV file: {path}") from exc


def _parse_mp3_id3v2(path: Path) -> AudioMetadata:
    # Bounded ID3 tag read only: whole-file read_bytes blew the
    # 1MB IPC body limit on any real MP3 and loaded it all into
    # memory (audio-check 2026-12-26).
    data = read_id3_tag_bytes(path)
    verdict = _judge("mp3", {"data_bytes": list(data)})
    return AudioMetadata(
        format=verdict["format"],
        title=verdict["title"],
        artist=verdict["artist"],
        album=verdict["album"],
    )


def parse_audio_metadata(path: str | Path) -> AudioMetadata:
    """按扩展名+文件头解析；未知格式 ValueError（fail-closed）。"""
    p = audio_path_or_raise(path)
    if p.is_file():
        suffix = p.suffix.lower()
        verdict = _judge("dispatch", {
            "is_file": True, "suffix_lower": suffix})
    else:
        suffix = ""
        verdict = _judge("dispatch", {
            "is_file": False, "suffix_lower": None})
    action = verdict["action"]
    if action == "not_found":
        raise ValueError(f"audio file not found: {p}")
    if action == "wav":
        return _parse_wav(p)
    if action == "mp3":
        return _parse_mp3_id3v2(p)
    raise ValueError(
        f"unsupported audio format for metadata slice: {suffix}")
