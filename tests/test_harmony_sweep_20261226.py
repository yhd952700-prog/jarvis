"""Harmony-sweep 2026-12-26: harmony judgement never fails open.

Harmony in this repo is simultaneous sounding notes in the
SMF parse judgement (TS midi core note pairing); there is no
chord/polyphony surface. The sustain pedal (CC64) was
ignored: a note-off while the pedal is down ended the note
immediately, so a pedalled chord was judged as finished
while it still sounds together. Pedal-down note-offs must
hold until the pedal lifts on that channel.
"""
HEADER = b"MThd" + (6).to_bytes(4, "big") + bytes(
    [0, 0, 0, 1, 0x01, 0xE0])  # format 0, 1 track, 480 tpq


def _track(events: bytes) -> bytes:
    return b"MTrk" + len(events).to_bytes(4, "big") + events


def _vlq(value: int) -> bytes:
    out = [value & 0x7F]
    value >>= 7
    while value:
        out.append(0x80 | (value & 0x7F))
        value >>= 7
    return bytes(reversed(out))


def _song(events: bytes) -> bytes:
    return HEADER + _track(events + bytes([0, 0xFF, 0x2F, 0]))


def test_harmony_value_authority():
    from src.common.harmony_value import (
        SUSTAIN_PEDAL_CONTROLLER, sustain_pedal_down_or_none)

    assert SUSTAIN_PEDAL_CONTROLLER == 64
    assert sustain_pedal_down_or_none(64, 127) is True
    assert sustain_pedal_down_or_none(64, 64) is True
    assert sustain_pedal_down_or_none(64, 63) is False
    assert sustain_pedal_down_or_none(64, 0) is False
    for bad in ((63, 127), (65, 127), (64, 128), (64, -1),
                (True, 127), (64, True), (64.0, 127),
                (64, float("nan")), ("64", 127), (64, None)):
        assert sustain_pedal_down_or_none(*bad) is None


def test_sustain_pedal_holds_chord_until_lift():
    from src.music.midi import parse_midi

    # Chord 60+64 on at 0, pedal down, keys released at 480,
    # pedal lifts at 960: both notes sound until 960.
    events = bytes([
        0, 0x90, 60, 64, 0, 0x90, 64, 64,
        0, 0xB0, 64, 127,
    ]) + _vlq(480) + bytes([
        0x80, 60, 64, 0, 0x80, 64, 64,
    ]) + _vlq(480) + bytes([0xB0, 64, 0])
    info = parse_midi(_song(events))
    assert [(n.pitch, n.start_tick, n.duration_ticks)
            for n in info.notes] == [(60, 0, 960), (64, 0, 960)]

    # Boundary: value 63 is pedal up, keys end the notes.
    events_up = bytes([
        0, 0x90, 60, 64, 0, 0xB0, 64, 63,
    ]) + _vlq(480) + bytes([0x80, 60, 64])
    info = parse_midi(_song(events_up))
    assert [(n.pitch, n.duration_ticks)
            for n in info.notes] == [(60, 480)]

    # Pedal never lifts: held notes end at the last tick,
    # like unclosed notes, never negative or unbounded.
    events_held = bytes([
        0, 0x90, 60, 64, 0, 0xB0, 64, 127,
    ]) + _vlq(480) + bytes([0x80, 60, 64]) \
        + _vlq(240) + bytes([0x90, 62, 64, 0, 0x80, 62, 64]) \
        + _vlq(240) + bytes([0xB0, 1, 0])
    info = parse_midi(_song(events_held))
    assert [(n.pitch, n.duration_ticks)
            for n in info.notes] == [(60, 960), (62, 240)]


def test_sustain_pedal_is_per_channel():
    from src.music.midi import parse_midi

    # Pedal down on channel 0 must not hold channel 1 notes,
    # and lifting channel 1 must not release channel 0.
    events = bytes([
        0, 0x90, 60, 64, 0, 0x91, 65, 64,
        0, 0xB0, 64, 127,
    ]) + _vlq(480) + bytes([
        0x80, 60, 64, 0, 0x81, 65, 64, 0, 0xB1, 64, 0,
    ]) + _vlq(480) + bytes([0xB0, 64, 0])
    info = parse_midi(_song(events))
    assert [(n.channel, n.pitch, n.duration_ticks)
            for n in info.notes] == [(0, 60, 960), (1, 65, 480)]
