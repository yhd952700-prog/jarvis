"""Melody-sweep 2026-12-26: melody judgement never fails open.

Melody in this repo is the SMF note sequence plus its key
signature meta event (FF 59 02 sf mi: sharps/flats as a
signed byte -7..7, major/minor flag 0/1) in the TS midi
judgement. A malformed key signature (wrong payload length,
more than seven sharps/flats, a mode flag other than major
or minor) was silently ignored like it was never written,
so a file claiming an impossible key parsed as a clean
melody -- the same fail-open trap the tempo and time
signature sweeps closed for their meta events.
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


def _key_signature(sf_byte: int, mi: int) -> bytes:
    return bytes([0, 0xFF, 0x59, 0x02, sf_byte, mi])


def test_melody_value_authority():
    from src.common.melody_value import (
        DEFAULT_KEY_SIGNATURE, key_signature_or_none,
        key_signature_tonic_pitch_class)

    assert DEFAULT_KEY_SIGNATURE == (0, 0)
    assert key_signature_or_none(0, 0) == (0, 0)      # C major
    assert key_signature_or_none(2, 0) == (2, 0)      # D major
    assert key_signature_or_none(-3, 1) == (-3, 1)    # C minor
    assert key_signature_or_none(7, 0) == (7, 0)      # C# major
    assert key_signature_or_none(-7, 1) == (-7, 1)    # Ab minor
    for bad in ((8, 0), (-8, 0), (127, 0), (-128, 1), (0, 2),
                (0, -1), (True, 0), (0, True), (2.0, 0),
                (float("nan"), 0), ("2", 0), (0, None)):
        assert key_signature_or_none(*bad) is None
    # Tonic pitch class (C=0): fifths from C, minor a
    # minor third below its relative major.
    assert key_signature_tonic_pitch_class(0, 0) == 0   # C
    assert key_signature_tonic_pitch_class(2, 0) == 2   # D
    assert key_signature_tonic_pitch_class(-1, 0) == 5  # F
    assert key_signature_tonic_pitch_class(0, 1) == 9   # A minor
    assert key_signature_tonic_pitch_class(-3, 1) == 0  # C minor
    for bad in ((8, 0), (0, 2), (True, 0), ("0", 0), (0, None)):
        assert key_signature_tonic_pitch_class(*bad) is None


def test_malformed_key_signature_refused_not_ignored():
    from src.music.midi import MidiError, parse_midi

    # Valid signatures still parse, duration unchanged.
    # sf is a signed byte: 0xFE is two flats (Bb major).
    for sf_byte, mi in ((0, 0), (2, 0), (0xFE, 0), (7, 0),
                        (0xF9, 1), (0, 1)):
        info = parse_midi(_song(_key_signature(sf_byte, mi)))
        assert info.duration_seconds == 0.5
        assert info.note_count == 1
    # Wrong payload lengths: SMF key signature is exactly
    # 2 bytes.
    for payload in (b"", b"\x00", b"\x00\x00\x00"):
        bad = _song(bytes([0, 0xFF, 0x59, len(payload)]) + payload)
        with pytest.raises(MidiError):
            parse_midi(bad)
    # More than seven sharps/flats is not a key, and the
    # mode flag is major (0) or minor (1), nothing else.
    for sf_byte, mi in ((8, 0), (0xF8, 0), (127, 0), (0x80, 1),
                        (0, 2), (0, 255)):
        with pytest.raises(MidiError):
            parse_midi(_song(_key_signature(sf_byte, mi)))


def test_transpose_refuses_malformed_key_signature():
    from src.music.midi import MidiError, transpose_midi

    bad = _song(_key_signature(8, 0))
    # Zero and nonzero transpose both validate first; a
    # malformed key is never carried into the output.
    for semitones in (0, 2, -2):
        with pytest.raises(MidiError):
            transpose_midi(bad, semitones)
    # A valid key signature transposes notes as before.
    good = _song(_key_signature(2, 0))
    assert transpose_midi(good, 0) == good
    assert transpose_midi(good, 2) != good
