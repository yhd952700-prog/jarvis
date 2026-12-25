"""Dual-engine 284th batch A: music MIDI judgement
sole authority is the TS core (music.midi)."""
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


def _track(events: bytes) -> bytes:
    return HEADER + b"MTrk" + len(events).to_bytes(4, "big") + events


SONG = _track(bytes([
    0, 0x90, 60, 64, 0x83, 0x60, 0x80, 60, 64, 0, 0xFF, 0x2F, 0,
]))


def test_parse_notes_and_duration():
    info = parse_midi(SONG)
    assert info.format == 0
    assert info.track_count == 1
    assert info.ticks_per_quarter == 480
    assert info.notes == [MidiNote(60, 64, 0, 0, 480)]
    assert info.duration_seconds == 0.5
    assert info.note_count == 1
    assert info.pitch_min == 60
    assert info.pitch_max == 60
    assert info.pitch_histogram == {60: 1}


def test_parse_refusals_keep_old_messages():
    with pytest.raises(MidiError, match="empty MIDI data"):
        parse_midi(b"")
    with pytest.raises(MidiError, match="missing MThd header"):
        parse_midi(b"not midi at all.....")
    with pytest.raises(MidiError, match="missing MTrk chunk"):
        parse_midi(HEADER)
    with pytest.raises(
            MidiError,
            match="running status without prior status byte"):
        parse_midi(_track(bytes([0, 62, 64])))


def test_transpose_and_drum_exemption():
    moved = transpose_midi(SONG, 2)
    assert parse_midi(moved).notes[0].pitch == 62
    assert transpose_midi(SONG, 0) is SONG
    drum = _track(bytes([0, 0x99, 127, 64, 0, 0x89, 127, 64]))
    assert transpose_midi(drum, 12) == drum
    with pytest.raises(
            MidiError,
            match=r"transpose by 100 pushes pitch 60 out of 0\.\.127"):
        transpose_midi(SONG, 100)


def test_transpose_type_errors_keep_old_messages():
    with pytest.raises(
            TypeError,
            match=r"unsupported operand type\(s\) for \+: "
                  r"'int' and 'str'"):
        transpose_midi(SONG, "2")
    with pytest.raises(
            TypeError,
            match="'float' object cannot be interpreted "
                  "as an integer"):
        transpose_midi(SONG, 1.5)


def test_stats_empty():
    info = MidiInfo(format=0, track_count=0, ticks_per_quarter=480)
    assert info.note_count == 0
    assert info.pitch_min is None
    assert info.pitch_max is None
    assert info.pitch_histogram == {}


def test_unclosed_note_held_to_last_tick():
    info = parse_midi(_track(bytes([0, 0x90, 65, 80, 10, 0xC0, 5])))
    assert info.notes == [MidiNote(65, 80, 0, 0, 10)]
