"""音乐组薄切片：MIDI 确定性解析/移调 + Space 隔离歌单/曲目元数据。

纯标准库实现（不引新依赖）：成熟候选 mido/pretty_midi（MIT）登记为
后续全量 MIDI 权威候选；mutagen/eyeD3 为 GPL 不嵌入专有包，本地
元数据只做 WAV（wave）+ ID3v2 文本帧的只读解析。
"""

from __future__ import annotations

import struct
import wave

import pytest

from src.music.metadata import parse_audio_metadata
from src.music.midi import MidiError, parse_midi, transpose_midi
from src.music.playlists import PlaylistStore


def _vlq(value: int) -> bytes:
    out = [value & 0x7F]
    value >>= 7
    while value:
        out.append((value & 0x7F) | 0x80)
        value >>= 7
    return bytes(reversed(out))


def _track(events: bytes) -> bytes:
    return b"MTrk" + struct.pack(">I", len(events)) + events


def _make_midi() -> bytes:
    # format 1, 2 tracks, 480 ticks/quarter; tempo 500000us = 120bpm
    header = b"MThd" + struct.pack(">IHHH", 6, 1, 2, 480)
    tempo_track = _track(
        b"\x00\xff\x51\x03\x07\xa1\x20"  # set_tempo 500000
        b"\x00\xff\x2f\x00"
    )
    # C4(60) on, +480 E4(64) on (running status), +480 both off
    notes = (
        b"\x00\x90\x3c\x64"
        + _vlq(480) + b"\x40\x64"
        + _vlq(480) + b"\x80\x3c\x40"
        + b"\x00\x40\x40"
        + b"\x00\xff\x2f\x00"
    )
    return header + tempo_track + _track(notes)


def test_parse_midi_stats_and_duration():
    info = parse_midi(_make_midi())
    assert info.format == 1
    assert info.track_count == 2
    assert info.ticks_per_quarter == 480
    assert info.note_count == 2
    assert info.pitch_min == 60
    assert info.pitch_max == 64
    assert info.pitch_histogram == {60: 1, 64: 1}
    # last event at tick 960 = 2 quarters at 120bpm = 1.0s
    assert info.duration_seconds == pytest.approx(1.0)
    assert [n.pitch for n in info.notes] == [60, 64]
    assert info.notes[0].duration_ticks == 960


def test_transpose_midi_shifts_notes_and_rejects_out_of_range():
    shifted = transpose_midi(_make_midi(), 12)
    info = parse_midi(shifted)
    assert [n.pitch for n in info.notes] == [72, 76]
    with pytest.raises(MidiError):
        transpose_midi(_make_midi(), 100)


def test_parse_midi_rejects_garbage():
    with pytest.raises(MidiError):
        parse_midi(b"not a midi file at all")
    with pytest.raises(MidiError):
        parse_midi(b"")


def test_playlist_store_space_isolation(tmp_path):
    store = PlaylistStore(tmp_path / "music.db")
    pl = store.create_playlist("space-a", "晨间歌单")
    track = store.add_track(
        "space-a", pl.id, title="Song One", artist="Artist",
        album="Album", duration_seconds=187.5,
        source_path="/music/one.wav", license_note="CC-BY-4.0",
    )
    assert track.playlist_id == pl.id
    assert [p.id for p in store.list_playlists("space-a")] == [pl.id]
    assert [t.title for t in store.list_tracks("space-a", pl.id)] == ["Song One"]
    # 跨 Space 负测：看不见、加不进、删不掉
    assert store.list_playlists("space-b") == []
    assert store.get_playlist("space-b", pl.id) is None
    assert store.list_tracks("space-b", pl.id) == []
    with pytest.raises(KeyError):
        store.add_track("space-b", pl.id, title="Intruder")
    assert store.delete_playlist("space-b", pl.id) is False
    assert store.get_playlist("space-a", pl.id) is not None
    # 本 Space 删除真生效
    assert store.delete_playlist("space-a", pl.id) is True
    assert store.list_playlists("space-a") == []
    assert store.list_tracks("space-a", pl.id) == []


def test_playlist_store_rejects_empty_space(tmp_path):
    store = PlaylistStore(tmp_path / "music.db")
    with pytest.raises(ValueError):
        store.create_playlist("", "无归属")
    with pytest.raises(ValueError):
        store.list_playlists("  ")


def test_parse_wav_metadata(tmp_path):
    path = tmp_path / "tone.wav"
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(44100)
        wf.writeframes(b"\x00\x00\x00\x00" * 44100)  # 1.0s stereo silence
    meta = parse_audio_metadata(path)
    assert meta.format == "wav"
    assert meta.duration_seconds == pytest.approx(1.0)
    assert meta.channels == 2
    assert meta.sample_rate == 44100


def _id3v23_frame(frame_id: bytes, text: str) -> bytes:
    payload = b"\x03" + text.encode("utf-8")  # encoding 3 = UTF-8
    return frame_id + struct.pack(">I", len(payload)) + b"\x00\x00" + payload


def test_parse_mp3_id3v2_metadata(tmp_path):
    frames = (
        _id3v23_frame(b"TIT2", "Blue Sky")
        + _id3v23_frame(b"TPE1", "The Band")
        + _id3v23_frame(b"TALB", "Greatest")
    )
    size = len(frames)
    syncsafe = bytes([
        (size >> 21) & 0x7F, (size >> 14) & 0x7F,
        (size >> 7) & 0x7F, size & 0x7F,
    ])
    path = tmp_path / "song.mp3"
    path.write_bytes(b"ID3\x03\x00\x00" + syncsafe + frames + b"\xff\xfb" + b"\x00" * 64)
    meta = parse_audio_metadata(path)
    assert meta.format == "mp3"
    assert meta.title == "Blue Sky"
    assert meta.artist == "The Band"
    assert meta.album == "Greatest"


def test_parse_metadata_unknown_format_fails_closed(tmp_path):
    path = tmp_path / "mystery.xyz"
    path.write_bytes(b"\x00\x01\x02\x03")
    with pytest.raises(ValueError):
        parse_audio_metadata(path)
