"""本地音频文件元数据只读解析：WAV（stdlib wave）+ MP3 ID3v2 文本帧。

成熟候选 mutagen（GPL-2.0-or-later）/ eyeD3（GPL-3.0）许可与本仓
专有包分发冲突，不嵌入；music-metadata（JS, MIT）是前端侧候选，
界面排队单一负责人，本切片不碰界面。FLAC/MP4/Ogg 等格式需要时
再按登记评估，不在此手写第二套全格式标签库——本模块只覆盖
确定性、无歧义的两种只读解析，未知格式 fail-closed。
"""

from __future__ import annotations

import struct
import wave
from dataclasses import dataclass
from pathlib import Path
from typing import Optional, Union


@dataclass
class AudioMetadata:
    format: str
    title: str = ""
    artist: str = ""
    album: str = ""
    duration_seconds: Optional[float] = None
    channels: Optional[int] = None
    sample_rate: Optional[int] = None


def _parse_wav(path: Path) -> AudioMetadata:
    try:
        with wave.open(str(path), "rb") as wf:
            frames = wf.getnframes()
            rate = wf.getframerate()
            return AudioMetadata(
                format="wav",
                duration_seconds=(frames / rate) if rate else None,
                channels=wf.getnchannels(),
                sample_rate=rate,
            )
    except (wave.Error, EOFError) as exc:
        raise ValueError(f"not a readable WAV file: {path}") from exc


_ID3_TEXT_FRAMES = {b"TIT2": "title", b"TPE1": "artist", b"TALB": "album"}


def _decode_id3_text(payload: bytes) -> str:
    if not payload:
        return ""
    encoding, raw = payload[0], payload[1:]
    codec = {0: "latin-1", 1: "utf-16", 2: "utf-16-be", 3: "utf-8"}.get(encoding)
    if codec is None:
        return ""
    return raw.decode(codec, errors="replace").strip("\x00").strip()


def _parse_mp3_id3v2(path: Path) -> AudioMetadata:
    data = path.read_bytes()
    meta = AudioMetadata(format="mp3")
    if len(data) < 10 or data[:3] != b"ID3":
        return meta  # 无标签的 MP3：格式认得，字段留空，不伪造
    major = data[3]
    if major not in (3, 4):
        raise ValueError(f"unsupported ID3v2.{major} tag")
    size = 0
    for byte in data[6:10]:  # syncsafe integer
        size = (size << 7) | (byte & 0x7F)
    pos, end = 10, min(10 + size, len(data))
    while pos + 10 <= end:
        frame_id = data[pos:pos + 4]
        if frame_id.strip(b"\x00") == b"":
            break  # padding
        raw_size = data[pos + 4:pos + 8]
        if major == 4:  # v2.4 帧长也是 syncsafe
            frame_size = 0
            for byte in raw_size:
                frame_size = (frame_size << 7) | (byte & 0x7F)
        else:
            frame_size = struct.unpack(">I", raw_size)[0]
        payload = data[pos + 10:pos + 10 + frame_size]
        field = _ID3_TEXT_FRAMES.get(frame_id)
        if field and len(payload) == frame_size:
            setattr(meta, field, _decode_id3_text(payload))
        if frame_size < 0:
            break
        pos += 10 + frame_size
    return meta


def parse_audio_metadata(path: Union[str, Path]) -> AudioMetadata:
    """按扩展名+文件头解析；未知格式 ValueError（fail-closed）。"""
    p = Path(path)
    if not p.is_file():
        raise ValueError(f"audio file not found: {p}")
    suffix = p.suffix.lower()
    if suffix == ".wav":
        return _parse_wav(p)
    if suffix == ".mp3":
        return _parse_mp3_id3v2(p)
    raise ValueError(f"unsupported audio format for metadata slice: {suffix}")
