"""Dual-engine 285th batch A: music audio-metadata
judgement sole authority is the TS core
(music.metadata)."""
import struct
import wave

import pytest

from src.music.metadata import parse_audio_metadata


def _frame(frame_id, payload, major=3):
    if major == 4:
        size = bytes([
            (len(payload) >> 21) & 0x7F,
            (len(payload) >> 14) & 0x7F,
            (len(payload) >> 7) & 0x7F,
            len(payload) & 0x7F,
        ])
    else:
        size = struct.pack(">I", len(payload))
    return frame_id + size + b"\x00\x00" + payload


def _mp3(tmp_path, frames, major=3, name="song.mp3"):
    size = len(frames)
    syncsafe = bytes([
        (size >> 21) & 0x7F, (size >> 14) & 0x7F,
        (size >> 7) & 0x7F, size & 0x7F,
    ])
    path = tmp_path / name
    path.write_bytes(
        b"ID3" + bytes([major, 0, 0]) + syncsafe + frames)
    return path


def test_wav_metadata(tmp_path):
    path = tmp_path / "tone.WAV"
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(44100)
        wf.writeframes(b"\x00\x00\x00\x00" * 22050)
    meta = parse_audio_metadata(path)
    assert meta.format == "wav"
    assert meta.duration_seconds == 0.5
    assert meta.channels == 2
    assert meta.sample_rate == 44100
    assert meta.title == ""


def test_wav_refusal_keeps_old_message(tmp_path):
    path = tmp_path / "bad.wav"
    path.write_bytes(b"not a wav file at all")
    with pytest.raises(
            ValueError, match="not a readable WAV file:"):
        parse_audio_metadata(path)


def test_mp3_id3v23_and_v24_text(tmp_path):
    frames = (
        _frame(b"TIT2", b"\x03Blue Sky")
        + _frame(b"TPE1", b"\x00The Band")
        + _frame(b"TALB", b"\x01\xff\xfeG\x00r\x00e\x00a\x00t\x00")
        + _frame(b"COMM", b"\x03ignored")
    )
    meta = parse_audio_metadata(_mp3(tmp_path, frames))
    assert (meta.format, meta.title, meta.artist, meta.album) == (
        "mp3", "Blue Sky", "The Band", "Great")
    frames4 = _frame(b"TIT2", b"\x03" + b"x" * 200, major=4)
    meta4 = parse_audio_metadata(
        _mp3(tmp_path, frames4, major=4, name="v4.mp3"))
    assert meta4.title == "x" * 200


def test_mp3_no_tag_and_unsupported_major(tmp_path):
    path = tmp_path / "raw.mp3"
    path.write_bytes(b"\xff\xfb" + b"\x00" * 32)
    meta = parse_audio_metadata(path)
    assert meta.format == "mp3"
    assert meta.title == meta.artist == meta.album == ""
    bad = _mp3(tmp_path, b"", major=2, name="v2.mp3")
    with pytest.raises(
            ValueError, match=r"unsupported ID3v2\.2 tag"):
        parse_audio_metadata(bad)


def test_missing_and_unsupported_format(tmp_path):
    with pytest.raises(
            ValueError, match="audio file not found:"):
        parse_audio_metadata(tmp_path / "gone.mp3")
    path = tmp_path / "mystery.flac"
    path.write_bytes(b"fLaC")
    with pytest.raises(
            ValueError,
            match="unsupported audio format for metadata "
                  r"slice: \.flac"):
        parse_audio_metadata(path)


def test_core_outage_fails_closed(tmp_path, monkeypatch):
    import src.dual_engine.audio_metadata_judgement as contract

    def down():
        raise contract.AudioMetadataContractError("core down")

    monkeypatch.setattr(contract, "default_client", down)
    path = _mp3(tmp_path, _frame(b"TIT2", b"\x03Blue"))
    with pytest.raises(
            contract.AudioMetadataContractError):
        parse_audio_metadata(path)
