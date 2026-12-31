"""audio-check 2026-12-26 guards: wav sample shape, playlist
text/duration shape, metadata path shape + bounded ID3 read."""
import io
import math
import wave

import numpy as np
import pytest

from src.music.metadata import AudioMetadata, parse_audio_metadata
from src.music.playlists import PlaylistStore
from src.voice.wav_codec import samples_to_wav_bytes


def test_wav_samples_shape_judged():
    ok = samples_to_wav_bytes(np.zeros(100, dtype=np.float32))
    with wave.open(io.BytesIO(ok)) as wf:
        assert wf.getnframes() == 100 and wf.getnchannels() == 1
    assert samples_to_wav_bytes([0.0, 0.5, -0.5])
    assert samples_to_wav_bytes([])
    for bad in (np.zeros((100, 2), dtype=np.float32), "abc", None,
                0.5, [object()], [[0.1], [0.2, 0.3]], [True, False],
                {"a": 1}, np.array([True, False]),
                np.array(["a", "b"]), np.zeros((2, 2, 2))):
        with pytest.raises(ValueError):
            samples_to_wav_bytes(bad)


def test_playlist_text_and_id_shape_judged(tmp_path):
    store = PlaylistStore(tmp_path / "p.db")
    for bad_space, bad_name in ((["s"], "n"), ("s", ["n"]), ("s", 123),
                                (123, "n")):
        with pytest.raises(ValueError):
            store.create_playlist(bad_space, bad_name)
    playlist = store.create_playlist("s", "n")
    with pytest.raises(ValueError):
        store.add_track("s", playlist.id, title=["t"])
    with pytest.raises(ValueError):
        store.add_track("s", playlist.id, title="t", artist=["a"])
    with pytest.raises(ValueError):
        store.add_track("s", ["x"], title="t")
    with pytest.raises(ValueError):
        store.get_playlist("s", ["x"])
    with pytest.raises(ValueError):
        store.delete_playlist("s", ["x"])
    with pytest.raises(ValueError):
        PlaylistStore(["x"])
    with pytest.raises(ValueError):
        PlaylistStore(tmp_path)


def test_track_duration_shape_judged(tmp_path):
    store = PlaylistStore(tmp_path / "p.db")
    playlist = store.create_playlist("s", "n")
    for bad in (math.nan, math.inf, -5, "abc", True, [1], {"a": 1}):
        with pytest.raises(ValueError):
            store.add_track("s", playlist.id, title="t",
                            duration_seconds=bad)
    track = store.add_track("s", playlist.id, title="ok",
                            duration_seconds=12.5)
    assert track.duration_seconds == 12.5
    rows = store.list_tracks("s", playlist.id)
    assert [r.title for r in rows] == ["ok"]
    assert rows[0].duration_seconds == 12.5


def test_metadata_path_shape_judged():
    for bad in (["x.mp3"], b"x.mp3", None, 123, {"a": 1}):
        with pytest.raises(ValueError):
            parse_audio_metadata(bad)
    with pytest.raises(ValueError):
        AudioMetadata(format=["wav"])
    with pytest.raises(ValueError):
        AudioMetadata(format="wav", duration_seconds=math.inf)
    with pytest.raises(ValueError):
        AudioMetadata(format="wav", channels=True)
    with pytest.raises(ValueError):
        AudioMetadata(format="wav", sample_rate=-16000)


def _id3_mp3(title: bytes, total_size: int) -> bytes:
    payload = b"\x03" + title
    frame = b"TIT2" + len(payload).to_bytes(4, "big") + b"\x00\x00" + payload
    size = len(frame)
    syncsafe = bytes([(size >> 21) & 0x7F, (size >> 14) & 0x7F,
                      (size >> 7) & 0x7F, size & 0x7F])
    head = b"ID3\x03\x00\x00" + syncsafe + frame
    return head + b"\x00" * (total_size - len(head))


def test_metadata_big_mp3_bounded_read(tmp_path):
    big = tmp_path / "big.mp3"
    big.write_bytes(_id3_mp3("Hello".encode(), 5 * 1024 * 1024))
    meta = parse_audio_metadata(big)
    assert meta.format == "mp3" and meta.title == "Hello"
    no_tag = tmp_path / "notag.mp3"
    no_tag.write_bytes(b"\xff\xfb" + b"\x00" * (5 * 1024 * 1024))
    meta = parse_audio_metadata(no_tag)
    assert meta.format == "mp3" and meta.title == ""
