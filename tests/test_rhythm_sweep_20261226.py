"""Rhythm-sweep 2026-12-26: rhythm judgement never fails open.

Rhythm in this repo is the SMF time-signature meta event
(FF 58 04 nn dd cc bb: beats per bar, denominator exponent,
MIDI clocks per metronome click, 32nd notes per quarter) plus
note on/off tick pairing in the TS midi judgement. Two
fail-open traps: a malformed time signature (wrong payload
length, zero beats per bar, zero clocks/32nds) was silently
ignored like it was never written, and a note-off in a later
track at an earlier tick closed a note that had not started
yet, producing a negative duration_ticks in the API view.
"""
import pytest

HEADER = b"MThd" + (6).to_bytes(4, "big") + bytes(
    [0, 0, 0, 1, 0x01, 0xE0])  # format 0, 1 track, 480 tpq


def _track(events: bytes) -> bytes:
    return b"MTrk" + len(events).to_bytes(4, "big") + events


def _song(meta_events: bytes) -> bytes:
    # Note on at tick 0, off at tick 480 (one quarter note).
    events = (meta_events
              + bytes([0, 0x90, 60, 64, 0x83, 0x60, 0x80, 60, 64,
                       0, 0xFF, 0x2F, 0]))
    return HEADER + _track(events)


def _time_signature(nn: int, dd: int, cc: int, bb: int) -> bytes:
    return bytes([0, 0xFF, 0x58, 0x04, nn, dd, cc, bb])


def test_rhythm_value_authority():
    from src.common.rhythm_value import (
        DEFAULT_TIME_SIGNATURE, time_signature_denominator,
        time_signature_or_none)

    assert DEFAULT_TIME_SIGNATURE == (4, 2, 24, 8)
    assert time_signature_or_none(3, 2, 24, 8) == (3, 2, 24, 8)
    assert time_signature_or_none(6, 3, 36, 8) == (6, 3, 36, 8)
    assert time_signature_denominator(2) == 4
    assert time_signature_denominator(3) == 8
    for bad in ((0, 2, 24, 8), (4, 2, 0, 8), (4, 2, 24, 0),
                (256, 2, 24, 8), (4, -1, 24, 8), (True, 2, 24, 8),
                (4.0, 2, 24, 8), (4, float("nan"), 24, 8),
                ("4", 2, 24, 8), (4, 2, 24, None)):
        assert time_signature_or_none(*bad) is None
    for bad in (-1, 256, True, 2.0, float("inf"), "2", None):
        assert time_signature_denominator(bad) is None


def test_malformed_time_signature_refused_not_ignored():
    from src.music.midi import MidiError, parse_midi

    # Valid signatures still parse, duration unchanged.
    assert parse_midi(
        _song(_time_signature(3, 2, 24, 8))).duration_seconds == 0.5
    assert parse_midi(
        _song(_time_signature(6, 3, 36, 8))).duration_seconds == 0.5
    # Wrong payload lengths: SMF time signature is exactly 4 bytes.
    for payload in (b"", b"\x03", b"\x03\x02\x18",
                    b"\x03\x02\x18\x08\x00"):
        bad = _song(bytes([0, 0xFF, 0x58, len(payload)]) + payload)
        with pytest.raises(MidiError):
            parse_midi(bad)
    # Zero beats per bar / clocks per click / 32nds per quarter
    # is not a rhythm: refuse, never silently ignore.
    for args in ((0, 2, 24, 8), (4, 2, 0, 8), (4, 2, 24, 0)):
        with pytest.raises(MidiError):
            parse_midi(_song(_time_signature(*args)))


def test_note_off_before_note_on_never_negative_duration():
    from src.music.midi import parse_midi

    header = b"MThd" + (6).to_bytes(4, "big") + bytes(
        [0, 1, 0, 2, 0x01, 0xE0])  # format 1, 2 tracks, 480 tpq
    # Track 1: note on at tick 960, never closed in its track.
    late_on = bytes([0x87, 0x40, 0x90, 60, 64, 0, 0xFF, 0x2F, 0])
    # Track 2: note off at tick 0 -- before that note starts.
    early_off = bytes([0, 0x80, 60, 64, 0, 0xFF, 0x2F, 0])
    info = parse_midi(header + _track(late_on) + _track(early_off))
    assert len(info.notes) == 1
    assert info.notes[0].start_tick == 960
    assert info.notes[0].duration_ticks >= 0
    # A later off in another track still closes it normally:
    # on at 960 (track 1), off at 1440 (track 2) = 480 ticks.
    later_off = bytes([0x8B, 0x20, 0x80, 60, 64, 0, 0xFF, 0x2F, 0])
    info = parse_midi(header + _track(late_on) + _track(later_off))
    assert info.notes[0].duration_ticks == 480
