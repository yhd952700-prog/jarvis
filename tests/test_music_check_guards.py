"""music-check 2026-12-26 guards: MIDI note/info direct
construction shape, stats mutation, bytes-like data,
explosion-safe facts, bool/huge semitones."""
import math

import pytest

from src.music.midi import (
    MidiError,
    MidiInfo,
    MidiNote,
    parse_midi,
    transpose_midi,
)

HEADER = b"MThd" + (6).to_bytes(4, "big") + bytes(
    [0, 0, 0, 1, 0x01, 0xE0])
_EVENTS = bytes([
    0, 0x90, 60, 64, 0x83, 0x60, 0x80, 60, 64, 0, 0xFF, 0x2F, 0,
])
SONG = HEADER + b"MTrk" + len(_EVENTS).to_bytes(4, "big") + _EVENTS


class _Boom:
    def __str__(self):
        raise RuntimeError("secret-token-boom")

    def __bool__(self):
        raise RuntimeError("secret-bool-boom")

    def __eq__(self, other):
        raise RuntimeError("secret-eq-boom")


def test_midi_note_and_info_shape_judged():
    assert MidiNote(60, 64, 0, 0, 480).pitch == 60
    for bad in ((["t"], 1, 0, 0, 1), (60, 999, 0, 0, 1),
                (60, 1, 99, 0, 1), (60, 1, 0, -1, 1),
                (60, 1, 0, 0, -5), (True, 1, 0, 0, 1),
                (60.5, 1, 0, 0, 1)):
        with pytest.raises(ValueError):
            MidiNote(*bad)
    info = MidiInfo(format=0, track_count=1, ticks_per_quarter=480,
                    notes=(MidiNote(60, 64, 0, 0, 480),),
                    duration_seconds=0.5)
    assert isinstance(info.notes, list) and info.note_count == 1
    for bad in (dict(format=["x"], track_count=1,
                     ticks_per_quarter=480),
                dict(format=0, track_count=-1,
                     ticks_per_quarter=480),
                dict(format=0, track_count=1,
                     ticks_per_quarter=0),
                dict(format=0, track_count=1,
                     ticks_per_quarter=480, notes="abc"),
                dict(format=0, track_count=1,
                     ticks_per_quarter=480, notes=[object()]),
                dict(format=0, track_count=1,
                     ticks_per_quarter=480,
                     duration_seconds=math.nan),
                dict(format=0, track_count=1,
                     ticks_per_quarter=480,
                     duration_seconds=-5)):
        with pytest.raises(ValueError):
            MidiInfo(**bad)


def test_midi_stats_mutated_garbage_no_leak():
    info = MidiInfo(format=0, track_count=1, ticks_per_quarter=480,
                    notes=[MidiNote(60, 64, 0, 0, 480)])
    info.notes[0].pitch = _Boom()
    with pytest.raises(ValueError) as exc:
        _ = info.note_count
    assert "secret" not in str(exc.value)
    info.notes = "abc"
    with pytest.raises(ValueError):
        _ = info.pitch_histogram


def test_midi_bytes_like_and_explosion_data():
    assert parse_midi(memoryview(SONG)).note_count == 1
    assert parse_midi(bytearray(SONG)).note_count == 1
    moved = transpose_midi(memoryview(SONG), 2)
    assert isinstance(moved, bytes)
    assert parse_midi(moved).notes[0].pitch == 62
    assert transpose_midi(memoryview(SONG), 0) == SONG
    for bad, message in (("", "empty MIDI data"),
                         ([], "empty MIDI data"),
                         (None, "empty MIDI data"),
                         ("x", "missing MThd header")):
        with pytest.raises(MidiError, match=message):
            parse_midi(bad)
    with pytest.raises(MidiError, match="missing MThd header"):
        parse_midi(_Boom())


def test_transpose_bool_and_explosion_semitones():
    with pytest.raises(TypeError):
        transpose_midi(SONG, True)
    with pytest.raises(TypeError):
        transpose_midi(SONG, False)
    with pytest.raises(TypeError) as exc:
        transpose_midi(SONG, _Boom())
    assert "secret" not in str(exc.value)
    with pytest.raises(TypeError) as exc:
        transpose_midi(SONG, {"token": "SECRET123"})
    assert "SECRET123" not in str(exc.value)


def test_transpose_huge_semitones_bounded():
    with pytest.raises(MidiError) as exc:
        transpose_midi(SONG, 10 ** 5000)
    assert len(str(exc.value)) < 200
    with pytest.raises(MidiError, match="transpose by 100 pushes"):
        transpose_midi(SONG, 100)
