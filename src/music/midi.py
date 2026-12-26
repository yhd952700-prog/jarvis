"""MIDI（SMF）确定性只读解析 + 移调：判定唯一权威在 TS 核。

定位（2026-12-21 音乐组审计）：作曲/编曲的成熟开源权威候选是
mido / pretty_midi（均 MIT）与 music21（BSD-3-Clause，乐谱语料另有
版权）；本切片只做无门槛的确定性处理（音符统计/时长/移调），
标准库可完成故不引新依赖、不动 SBOM/锁文件。需要端口 I/O、
piano-roll、乐谱分析时按登记引入 mido/pretty_midi/music21 替换
本模块，不并存第二套 MIDI 解析权威。

双引擎（dual284 A）：SMF 判定（MThd/MTrk 接受、VLQ 与 running
status 事件行走、note 配对、tempo 图时长、移调越界与鼓通道豁免、
音高统计）唯一权威是 sidecar/src/midi-judgement.ts（IPC
music.midi，global_legacy 信封）；本模块只探针提取 typed facts
（bytes-like 类别与字节值、semitones 零相等与数值类别/文本、
音高文本）并按裁定回填 MidiError/IndexError/TypeError 原文案，
Python 旧判定已删。核不可用即 fail-closed，不伪造裁定。

语音 STT/TTS 不在此重造：唯一权威仍是 src/voice/（faster-whisper
MIT 含权重、Kokoro Apache-2.0 含权重）。
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from src.common.tempo_value import DEFAULT_TEMPO_US  # noqa: F401


class MidiError(ValueError):
    """MIDI 数据不合法或移调越界（fail-closed，不猜测修复）。"""


@dataclass
class MidiNote:
    pitch: int
    velocity: int
    channel: int
    start_tick: int
    duration_ticks: int


def _judge(method: str, params: dict[str, Any]) -> dict[str, Any]:
    from src.dual_engine.midi_judgement import (
        GLOBAL_SPACE,
        MidiRefusalError,
        judge,
    )

    try:
        return judge(method, GLOBAL_SPACE, params)
    except MidiRefusalError as exc:
        verdict = dict(exc.params)
        if "pitch" not in verdict:
            tail = str(exc).rsplit("pitch=", 1)
            if len(tail) == 2 and tail[1].isdigit():
                verdict["pitch"] = int(tail[1])
        raise _refill_error(exc.reason, verdict, params) from None


_ERROR_TEXT = {
    "empty_data": "empty MIDI data",
    "missing_mthd": "missing MThd header",
    "mthd_too_small": "MThd length too small",
    "smpte_division": "SMPTE time division not supported in this slice",
    "zero_division": "ticks-per-quarter is zero",
    "missing_mtrk": "missing MTrk chunk",
    "mtrk_short": "truncated MTrk chunk",
    "vlq_short": "truncated variable-length quantity",
    "vlq_too_long": "variable-length quantity too long",
    "track_event_short": "truncated track event",
    "running_status_without_prior":
        "running status without prior status byte",
    "meta_event_short": "truncated meta event",
    "meta_payload_short": "truncated meta payload",
    "sysex_payload_short": "truncated sysex payload",
    "invalid_channel_payload": "invalid channel event payload",
    "invalid_tempo": "invalid tempo event",
    "invalid_time_signature": "invalid time signature event",
    "invalid_key_signature": "invalid key signature event",
}


def _refill_error(reason: str, verdict: dict[str, Any],
                  params: dict[str, Any]) -> Exception:
    if reason in _ERROR_TEXT:
        return MidiError(_ERROR_TEXT[reason])
    if reason == "index_error":
        if params.get("data_type") == "bytearray":
            return IndexError("bytearray index out of range")
        return IndexError("index out of range")
    if reason == "transpose_out_of_range":
        return MidiError(
            f"transpose by {params.get('semi_text')} pushes pitch "
            f"{verdict.get('pitch')} out of 0..127"
        )
    if reason == "type_error_add":
        return TypeError(
            "unsupported operand type(s) for +: 'int' and "
            f"'{params.get('semi_type')}'"
        )
    if reason == "type_error_assign":
        return TypeError(
            f"'{params.get('semi_type')}' object cannot be "
            "interpreted as an integer"
        )
    from src.dual_engine.midi_judgement import MidiRefusalError

    return MidiRefusalError(reason, f"midi core refused: {reason}",
                            verdict)


def _data_facts(data: Any) -> dict[str, Any]:
    if isinstance(data, (bytes, bytearray)):
        return {"data_kind": "bytes", "data_bytes": list(data),
                "data_type": type(data).__name__}
    return {"data_kind": "other", "data_nonempty": bool(data)}


@dataclass
class MidiInfo:
    format: int
    track_count: int
    ticks_per_quarter: int
    notes: list[MidiNote] = field(default_factory=list)
    duration_seconds: float = 0.0

    def _stats(self) -> dict[str, Any]:
        texts = []
        for note in self.notes:
            pitch = note.pitch
            if isinstance(pitch, (bool, int)):
                texts.append(str(pitch))
            elif isinstance(pitch, float):
                texts.append(repr(pitch))
            else:
                texts.append(str(pitch))
        return _judge("stats", {"pitch_texts": texts})

    @property
    def note_count(self) -> int:
        return int(self._stats()["note_count"])

    @property
    def pitch_min(self) -> int | None:
        text = self._stats()["pitch_min_text"]
        return None if text is None else _pitch_value(text)

    @property
    def pitch_max(self) -> int | None:
        text = self._stats()["pitch_max_text"]
        return None if text is None else _pitch_value(text)

    @property
    def pitch_histogram(self) -> dict[int, int]:
        return {
            _pitch_value(text): count
            for text, count in self._stats()["histogram"]
        }


def _pitch_value(text: str) -> Any:
    if text in ("True", "False"):
        return text == "True"
    try:
        return int(text)
    except ValueError:
        return float(text)


def parse_midi(data: bytes) -> MidiInfo:
    """解析 SMF：音符（on/off 配对）、音高统计、按 tempo 图算时长。"""
    verdict = _judge("parse", _data_facts(data))
    return MidiInfo(
        format=verdict["format"],
        track_count=verdict["track_count"],
        ticks_per_quarter=verdict["ticks_per_quarter"],
        notes=[
            MidiNote(pitch=pitch, velocity=velocity, channel=channel,
                     start_tick=start, duration_ticks=duration)
            for pitch, velocity, channel, start, duration
            in verdict["notes"]
        ],
        duration_seconds=verdict["duration_seconds"],
    )


def transpose_midi(data: bytes, semitones: int) -> bytes:
    """移调并重写 SMF：只改 note on/off 的音高字节，其余逐字节保留。

    任一音高移出 0..127 即 MidiError（fail-closed，不钳制不丢音）。
    鼓通道（channel 9）不移调——鼓音高是乐器编号，移了就换乐器。

    Pitch-sweep 2026-12-26: nonzero transpose parse-validates
    first, like transpose-by-zero already did. Without this a
    malformed pitch byte (>=128) shifted negative was silently
    rewritten into valid-looking bytes instead of refusing.
    Type-error semitones skip pre-validation so their old
    messages from the TS judgement stay exact.
    """
    if isinstance(semitones, int):
        parse_midi(data)
    params = _data_facts(data)
    params["semi_is_zero"] = bool(semitones == 0)
    if isinstance(semitones, bool):
        params["semi_kind"] = "int"
        params["semi_value_text"] = str(int(semitones))
        params["semi_text"] = str(semitones)
        params["semi_type"] = "bool"
    elif isinstance(semitones, int):
        params["semi_kind"] = "int"
        params["semi_value_text"] = str(semitones)
        params["semi_text"] = str(semitones)
        params["semi_type"] = "int"
    elif isinstance(semitones, float):
        params["semi_kind"] = "float"
        params["semi_text"] = repr(semitones)
        params["semi_type"] = "float"
    else:
        params["semi_kind"] = "other"
        params["semi_text"] = str(semitones)
        params["semi_type"] = type(semitones).__name__
    verdict = _judge("transpose", params)
    if verdict["unchanged"]:
        return data
    out = bytearray(data)
    for offset, pitch in verdict["patches"]:
        out[offset] = pitch
    return bytes(out)
