"""MIDI（SMF）确定性只读解析 + 移调：纯标准库，零新依赖。

定位（2026-12-21 音乐组审计）：作曲/编曲的成熟开源权威候选是
mido / pretty_midi（均 MIT）与 music21（BSD-3-Clause，乐谱语料另有
版权）；本切片只做无门槛的确定性处理（音符统计/时长/移调），
标准库可完成故不引新依赖、不动 SBOM/锁文件。需要端口 I/O、
piano-roll、乐谱分析时按登记引入 mido/pretty_midi/music21 替换
本模块，不并存第二套 MIDI 解析权威。

语音 STT/TTS 不在此重造：唯一权威仍是 src/voice/（faster-whisper
MIT 含权重、Kokoro Apache-2.0 含权重）。
"""

from __future__ import annotations

import struct
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

DEFAULT_TEMPO_US = 500_000  # 120 BPM，SMF 默认


class MidiError(ValueError):
    """MIDI 数据不合法或移调越界（fail-closed，不猜测修复）。"""


@dataclass
class MidiNote:
    pitch: int
    velocity: int
    channel: int
    start_tick: int
    duration_ticks: int


@dataclass
class MidiInfo:
    format: int
    track_count: int
    ticks_per_quarter: int
    notes: List[MidiNote] = field(default_factory=list)
    duration_seconds: float = 0.0

    @property
    def note_count(self) -> int:
        return len(self.notes)

    @property
    def pitch_min(self) -> Optional[int]:
        return min((n.pitch for n in self.notes), default=None)

    @property
    def pitch_max(self) -> Optional[int]:
        return max((n.pitch for n in self.notes), default=None)

    @property
    def pitch_histogram(self) -> Dict[int, int]:
        hist: Dict[int, int] = {}
        for note in self.notes:
            hist[note.pitch] = hist.get(note.pitch, 0) + 1
        return hist


def _read_vlq(data: bytes, pos: int) -> Tuple[int, int]:
    value = 0
    for _ in range(5):
        if pos >= len(data):
            raise MidiError("truncated variable-length quantity")
        byte = data[pos]
        pos += 1
        value = (value << 7) | (byte & 0x7F)
        if not byte & 0x80:
            return value, pos
    raise MidiError("variable-length quantity too long")


def _parse_header(data: bytes) -> Tuple[int, int, int, int]:
    if len(data) < 14 or data[:4] != b"MThd":
        raise MidiError("missing MThd header")
    length, fmt, tracks, division = struct.unpack(">IHHH", data[4:14])
    if length < 6:
        raise MidiError("MThd length too small")
    if division & 0x8000:
        raise MidiError("SMPTE time division not supported in this slice")
    if division == 0:
        raise MidiError("ticks-per-quarter is zero")
    return fmt, tracks, division, 8 + length


def _iter_track_events(
    data: bytes, start: int, end: int
) -> List[Tuple[int, int, bytes]]:
    """返回 (abs_tick, status, payload)；meta/sysex status 为 0xFF/0xF0。"""
    events: List[Tuple[int, int, bytes]] = []
    pos = start
    tick = 0
    running: Optional[int] = None
    while pos < end:
        delta, pos = _read_vlq(data, pos)
        tick += delta
        if pos >= end:
            raise MidiError("truncated track event")
        byte = data[pos]
        if byte & 0x80:
            status = byte
            pos += 1
            running = status if status < 0xF0 else None
        elif running is not None:
            status = running
        else:
            raise MidiError("running status without prior status byte")
        if status == 0xFF:  # meta
            if pos >= end:
                raise MidiError("truncated meta event")
            meta_type = data[pos]
            pos += 1
            size, pos = _read_vlq(data, pos)
            payload = data[pos:pos + size]
            if len(payload) != size:
                raise MidiError("truncated meta payload")
            pos += size
            events.append((tick, 0xFF, bytes([meta_type]) + payload))
        elif status in (0xF0, 0xF7):  # sysex
            size, pos = _read_vlq(data, pos)
            payload = data[pos:pos + size]
            if len(payload) != size:
                raise MidiError("truncated sysex payload")
            pos += size
            events.append((tick, status, payload))
        else:
            kind = status & 0xF0
            size = 1 if kind in (0xC0, 0xD0) else 2
            payload = data[pos:pos + size]
            if len(payload) != size or any(b & 0x80 for b in payload):
                raise MidiError("invalid channel event payload")
            pos += size
            events.append((tick, status, payload))
    return events


def _track_bounds(data: bytes, pos: int, track_count: int):
    bounds = []
    for _ in range(track_count):
        if pos + 8 > len(data) or data[pos:pos + 4] != b"MTrk":
            raise MidiError("missing MTrk chunk")
        size = struct.unpack(">I", data[pos + 4:pos + 8])[0]
        start = pos + 8
        end = start + size
        if end > len(data):
            raise MidiError("truncated MTrk chunk")
        bounds.append((start, end))
        pos = end
    return bounds


def parse_midi(data: bytes) -> MidiInfo:
    """解析 SMF：音符（on/off 配对）、音高统计、按 tempo 图算时长。"""
    if not data:
        raise MidiError("empty MIDI data")
    fmt, track_count, division, pos = _parse_header(data)
    bounds = _track_bounds(data, pos, track_count)

    tempo_events: List[Tuple[int, int]] = [(0, DEFAULT_TEMPO_US)]
    open_notes: Dict[Tuple[int, int], List[Tuple[int, int]]] = {}
    notes: List[MidiNote] = []
    last_tick = 0
    for start, end in bounds:
        for tick, status, payload in _iter_track_events(data, start, end):
            last_tick = max(last_tick, tick)
            if status == 0xFF and payload[:1] == b"\x51" and len(payload) == 4:
                tempo_events.append((tick, int.from_bytes(payload[1:], "big")))
                continue
            kind = status & 0xF0
            channel = status & 0x0F
            if kind == 0x90 and payload[1] > 0:
                open_notes.setdefault((channel, payload[0]), []).append(
                    (tick, payload[1])
                )
            elif kind == 0x80 or (kind == 0x90 and payload[1] == 0):
                stack = open_notes.get((channel, payload[0]))
                if stack:
                    start_tick, velocity = stack.pop(0)
                    notes.append(MidiNote(
                        pitch=payload[0], velocity=velocity, channel=channel,
                        start_tick=start_tick,
                        duration_ticks=tick - start_tick,
                    ))
    # 未闭合音符：时长记到文件末尾，不丢弃也不伪造 off 事件
    for (channel, pitch), stack in open_notes.items():
        for start_tick, velocity in stack:
            notes.append(MidiNote(
                pitch=pitch, velocity=velocity, channel=channel,
                start_tick=start_tick,
                duration_ticks=max(0, last_tick - start_tick),
            ))
    notes.sort(key=lambda n: (n.start_tick, n.channel, n.pitch))

    # tempo 图积分：tick -> 秒
    tempo_events.sort()
    seconds = 0.0
    prev_tick, prev_tempo = tempo_events[0]
    for tick, tempo in tempo_events[1:]:
        if tick > last_tick:
            break
        seconds += (tick - prev_tick) * prev_tempo / division / 1_000_000
        prev_tick, prev_tempo = tick, tempo
    seconds += (last_tick - prev_tick) * prev_tempo / division / 1_000_000

    return MidiInfo(
        format=fmt, track_count=track_count, ticks_per_quarter=division,
        notes=notes, duration_seconds=seconds,
    )


def transpose_midi(data: bytes, semitones: int) -> bytes:
    """移调并重写 SMF：只改 note on/off 的音高字节，其余逐字节保留。

    任一音高移出 0..127 即 MidiError（fail-closed，不钳制不丢音）。
    鼓通道（channel 9）不移调——鼓音高是乐器编号，移了就换乐器。
    """
    if semitones == 0:
        parse_midi(data)  # 仍校验合法性
        return data
    fmt, track_count, division, pos = _parse_header(data)
    bounds = _track_bounds(data, pos, track_count)
    out = bytearray(data)
    for start, end in bounds:
        # 重新走一遍事件，记录 note 事件音高字节的绝对偏移
        p = start
        running: Optional[int] = None
        while p < end:
            _, p = _read_vlq(data, p)
            byte = data[p]
            if byte & 0x80:
                status = byte
                p += 1
                running = status if status < 0xF0 else None
            elif running is not None:
                status = running
            else:
                raise MidiError("running status without prior status byte")
            if status == 0xFF:
                p += 1
                size, p = _read_vlq(data, p)
                p += size
            elif status in (0xF0, 0xF7):
                size, p = _read_vlq(data, p)
                p += size
            else:
                kind = status & 0xF0
                size = 1 if kind in (0xC0, 0xD0) else 2
                if kind in (0x80, 0x90) and (status & 0x0F) != 9:
                    new_pitch = data[p] + semitones
                    if not 0 <= new_pitch <= 127:
                        raise MidiError(
                            f"transpose by {semitones} pushes pitch "
                            f"{data[p]} out of 0..127"
                        )
                    out[p] = new_pitch
                p += size
    return bytes(out)
