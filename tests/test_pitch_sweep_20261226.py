"""Pitch-sweep 2026-12-26: pitch judgement never fails open.

Pitch in this repo is MIDI pitch (0..127) and transpose
semitones. Parse validates channel payload bytes (<128), and
transpose-by-zero parse-validates too, but transpose-by-nonzero
walked raw bytes: a malformed pitch byte 200 transposed by
-100 silently rewrote invalid MIDI into valid-looking bytes
instead of refusing. At the gateway, JSON ``true`` was
accepted as semitones=1 (bool is never a pitch shift).
"""
import pytest

HEADER = b"MThd" + (6).to_bytes(4, "big") + bytes(
    [0, 0, 0, 1, 0x01, 0xE0])


def _track(events: bytes) -> bytes:
    return HEADER + b"MTrk" + len(events).to_bytes(4, "big") + events


SONG = _track(bytes([
    0, 0x90, 60, 64, 0x83, 0x60, 0x80, 60, 64, 0, 0xFF, 0x2F, 0,
]))


def test_pitch_value_authority():
    from src.common.pitch_value import (
        midi_pitch_or_none, semitones_or_none, transposed_pitch_or_none)

    assert midi_pitch_or_none(0) == 0
    assert midi_pitch_or_none(127) == 127
    for bad in (-1, 128, 200, True, False, 60.0, float("nan"),
                float("inf"), "60", None):
        assert midi_pitch_or_none(bad) is None
    assert semitones_or_none(0) == 0
    assert semitones_or_none(-127) == -127
    assert semitones_or_none(127) == 127
    for bad in (-128, 128, True, 1.5, float("nan"), "2", None):
        assert semitones_or_none(bad) is None
    assert transposed_pitch_or_none(60, 12) == 72
    assert transposed_pitch_or_none(60, 100) is None
    assert transposed_pitch_or_none(200, -100) is None
    assert transposed_pitch_or_none(60, True) is None


def test_transpose_refuses_malformed_pitch_byte():
    from src.music.midi import MidiError, parse_midi, transpose_midi

    # Pitch byte 200 is not a MIDI data byte: parse refuses it,
    # and transpose must refuse too instead of rewriting it to
    # a valid-looking 100.
    bad = _track(bytes([0, 0x90, 200, 64, 0, 0x80, 200, 64]))
    with pytest.raises(MidiError):
        parse_midi(bad)
    with pytest.raises(MidiError):
        transpose_midi(bad, -100)
    # Malformed velocity byte likewise refuses, not patches.
    bad_vel = _track(bytes([0, 0x90, 60, 200, 0, 0x80, 60, 64]))
    with pytest.raises(MidiError):
        transpose_midi(bad_vel, 2)
    # Valid song still transposes; type errors keep old messages.
    assert parse_midi(transpose_midi(SONG, 2)).notes[0].pitch == 62
    with pytest.raises(TypeError):
        transpose_midi(SONG, "2")


def test_gateway_semitones_bool_refused():
    from pydantic import ValidationError

    from src.gateway.biz_api import MidiTransposeIn

    ok = MidiTransposeIn(space_id="s", data_b64="AA==", semitones=2)
    assert ok.semitones == 2
    for bad in (True, False):
        with pytest.raises(ValidationError):
            MidiTransposeIn(space_id="s", data_b64="AA==",
                            semitones=bad)
