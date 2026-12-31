"""音乐面形状判定唯一权威（music-check 2026-12-26）。

只判形状，不判业务：MIDI 音符/信息直构垃圾原照存（容器
pitch、velocity 999、channel 99、负 tick、NaN 时长），统计时
``str(pitch)`` 爆炸对象漏原文；memoryview 合法 MIDI 原被当
other 误报缺 MThd，爆炸对象 ``bool(data)`` 漏原文；bool
semitones 原照 +1 移调（pitch-sweep 只修网关、直调残留），
爆炸/容器 semitones ``==``/``str()`` 漏原文，天文整数
semitones ``str()`` 撞 int 转字符串上限崩。SMF 判定（MThd/
MTrk/VLQ/配对/tempo/移调越界）仍归 TS 核，本模块不复制；
时长形状委托 audio_value。
"""
from __future__ import annotations

from typing import Any

from src.common.audio_value import audio_duration_or_none

#: semitones 文本有界：超过此位数只送哨兵值给 TS 裁定
#: （仍必越界），文案用 huge/-huge，不撞 int 转字符串上限。
_MAX_SEMI_DIGITS = 18
_SEMI_SENTINEL = 10 ** 18


def midi_int_or_raise(value: Any, field: str, low: int,
                      high: int | None) -> int:
    if type(value) is not int or type(low) is not int \
            or (high is not None and type(high) is not int) \
            or value < low or (high is not None and value > high):
        raise ValueError(f"{field} must be an integer in range")
    return value


def midi_note_fields_or_raise(pitch: Any, velocity: Any,
                              channel: Any, start_tick: Any,
                              duration_ticks: Any) -> None:
    midi_int_or_raise(pitch, "pitch", 0, 127)
    midi_int_or_raise(velocity, "velocity", 0, 127)
    midi_int_or_raise(channel, "channel", 0, 15)
    midi_int_or_raise(start_tick, "start_tick", 0, None)
    midi_int_or_raise(duration_ticks, "duration_ticks", 0, None)


def midi_notes_or_raise(notes: Any, note_type: type) -> list:
    if type(notes) not in (list, tuple):
        raise ValueError("notes must be a list of MidiNote")
    out = list(notes)
    for note in out:
        if not isinstance(note, note_type):
            raise ValueError("notes must be a list of MidiNote")
        midi_note_fields_or_raise(
            note.pitch, note.velocity, note.channel,
            note.start_tick, note.duration_ticks)
    return out


def midi_info_fields_or_raise(format_: Any, track_count: Any,
                              ticks_per_quarter: Any,
                              duration_seconds: Any) -> float:
    midi_int_or_raise(format_, "format", 0, 2)
    midi_int_or_raise(track_count, "track_count", 0, 65535)
    midi_int_or_raise(ticks_per_quarter, "ticks_per_quarter",
                      1, 32767)
    if duration_seconds is None:
        raise ValueError("duration_seconds must be a number")
    return audio_duration_or_none(duration_seconds,
                                  max_seconds=None)


def midi_data_facts(data: Any) -> dict[str, Any]:
    """bytes-like（bytes/bytearray/memoryview）送字节值；其余
    只送空/非空类别，绝不 bool()/str() 任意对象。"""
    if isinstance(data, (bytes, bytearray, memoryview)):
        raw = bytes(data)
        return {"data_kind": "bytes", "data_bytes": list(raw),
                "data_type": type(data).__name__}
    if data is None or (
            type(data) in (str, list, tuple, dict, set, frozenset)
            and len(data) == 0) or (
            type(data) in (int, float) and data == 0):
        return {"data_kind": "other", "data_nonempty": False}
    return {"data_kind": "other", "data_nonempty": True}


def semitone_facts(semitones: Any) -> dict[str, Any]:
    """semitones 探针事实：bool 拒绝（绝非移调），爆炸/容器
    只送类型名，天文整数送哨兵+有界文案。"""
    if isinstance(semitones, bool):
        raise TypeError(
            "'bool' object cannot be interpreted as an integer")
    if type(semitones) is int:
        if semitones.bit_length() > 63:
            sign = "-" if semitones < 0 else ""
            return {"semi_is_zero": False, "semi_kind": "int",
                    "semi_value_text": f"{sign}{_SEMI_SENTINEL}",
                    "semi_text": f"{sign}huge",
                    "semi_type": "int"}
        text = str(semitones)
        return {"semi_is_zero": semitones == 0,
                "semi_kind": "int", "semi_value_text": text,
                "semi_text": text, "semi_type": "int"}
    if type(semitones) is float:
        return {"semi_is_zero": semitones == 0.0,
                "semi_kind": "float",
                "semi_text": repr(semitones),
                "semi_type": "float"}
    return {"semi_is_zero": False, "semi_kind": "other",
            "semi_text": "",
            "semi_type": type(semitones).__name__}
