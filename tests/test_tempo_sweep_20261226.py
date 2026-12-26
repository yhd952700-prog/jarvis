"""Tempo-sweep 2026-12-26: tempo judgement never fails open.

Tempo in this repo is the SMF set-tempo meta event (FF 51 03,
microseconds per quarter note) feeding duration integration in
the TS midi judgement. Three fail-open traps: a set-tempo with
the wrong payload length was silently ignored (duration fell
back to the 120 BPM default), a tempo of 0 us/beat (infinite
BPM) was accepted and zeroed the duration, and an explicit
faster-than-default tempo at tick 0 lost to the default because
tempo events sorted by tempo value within a tick instead of
file order.
"""
import pytest

HEADER = b"MThd" + (6).to_bytes(4, "big") + bytes(
    [0, 0, 0, 1, 0x01, 0xE0])  # format 0, 1 track, 480 tpq


def _song(tempo_events: bytes) -> bytes:
    # Note on at tick 0, off at tick 480 (one quarter note).
    events = (tempo_events
              + bytes([0, 0x90, 60, 64, 0x83, 0x60, 0x80, 60, 64,
                       0, 0xFF, 0x2F, 0]))
    return HEADER + b"MTrk" + len(events).to_bytes(4, "big") + events


def _tempo(us: int) -> bytes:
    return bytes([0, 0xFF, 0x51, 0x03]) + us.to_bytes(3, "big")


def test_tempo_value_authority():
    from src.common.tempo_value import (
        DEFAULT_TEMPO_US, tempo_us_or_none)

    assert DEFAULT_TEMPO_US == 500_000
    assert tempo_us_or_none(500_000) == 500_000
    assert tempo_us_or_none(1) == 1
    assert tempo_us_or_none(0xFF_FFFF) == 0xFF_FFFF
    for bad in (0, -1, 0x100_0000, True, False, 500_000.0,
                float("nan"), float("inf"), "500000", None):
        assert tempo_us_or_none(bad) is None


def test_malformed_tempo_refused_not_ignored():
    from src.music.midi import MidiError, parse_midi

    # Wrong payload lengths: SMF set-tempo is exactly 3 bytes.
    for payload in (b"", b"\x07", b"\x07\xa1", b"\x07\xa1\x20\x00"):
        bad = _song(bytes([0, 0xFF, 0x51, len(payload)]) + payload)
        with pytest.raises(MidiError):
            parse_midi(bad)
    # Zero tempo is infinite BPM: refuse, never zero duration.
    with pytest.raises(MidiError):
        parse_midi(_song(_tempo(0)))


def test_explicit_tempo_at_tick_zero_wins():
    from src.music.midi import parse_midi

    # 250000 us = 240 BPM: one quarter lasts 0.25s, and the
    # explicit tempo must beat the 120 BPM default.
    assert parse_midi(_song(_tempo(250_000))).duration_seconds == 0.25
    # Slower than default also wins: 1000000 us = 60 BPM.
    assert parse_midi(_song(_tempo(1_000_000))).duration_seconds == 1.0
    # No tempo event: SMF default 120 BPM, one quarter = 0.5s.
    assert parse_midi(_song(b"")).duration_seconds == 0.5
    # Same tick twice: last in file wins, not the larger value.
    both = _tempo(250_000) + _tempo(1_000_000)
    assert parse_midi(_song(both)).duration_seconds == 1.0
    both_rev = _tempo(1_000_000) + _tempo(250_000)
    assert parse_midi(_song(both_rev)).duration_seconds == 0.25
