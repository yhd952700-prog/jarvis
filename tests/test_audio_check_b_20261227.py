"""audio-check-b guards: exact/bounded/secret audio shapes,
evil hooks, verdict refill, tampered playlist rows."""
import math
import os
import sqlite3

import numpy as np
import pytest

from src.common.audio_value import (
    audio_duration_or_none, audio_path_or_raise,
    audio_positive_int_or_none, audio_text_or_raise,
    read_id3_tag_bytes, wav_samples_or_raise,
)
from src.music import metadata as metadata_mod
from src.music import playlists as playlists_mod
from src.music.metadata import AudioMetadata, _num_fact
from src.music.playlists import Playlist, PlaylistStore, Track
from src.voice.wav_codec import samples_to_wav_bytes

SECRET = "sk-" + "a" * 40


class EvilFloat(float):
    def __new__(cls):
        return super().__new__(cls, 1.0)

    def __float__(self):
        return 999999.0


class EvilPath(os.PathLike):
    def __fspath__(self):
        return "/etc/passwd"


class EvilList(list):
    def __iter__(self):
        return iter([0.9] * 5)


def test_text_duration_positive_exact_bounded_secret():
    assert audio_text_or_raise("hello", "title") == "hello"
    assert audio_text_or_raise(None, "title") == ""
    for bad in ("x" * 10001, SECRET, "a\u202eb", "a\ud800b",
                "a\x00b"):
        with pytest.raises(ValueError):
            audio_text_or_raise(bad, "title")
    assert audio_duration_or_none(12.5) == 12.5
    for bad in (EvilFloat(), 10 ** 400, -1, math.inf):
        with pytest.raises(ValueError):
            audio_duration_or_none(bad)
    with pytest.raises(ValueError):
        audio_duration_or_none(5, max_seconds=EvilFloat())
    assert audio_positive_int_or_none(2, "channels") == 2
    with pytest.raises(ValueError):
        audio_positive_int_or_none(10 ** 18, "channels")
    with pytest.raises(ValueError):
        AudioMetadata(format="wav", title=SECRET)
    with pytest.raises(ValueError):
        AudioMetadata(format="wav", channels=10 ** 18)
    with pytest.raises(ValueError):
        AudioMetadata(format="wav", sample_rate=10 ** 18)
    with pytest.raises(ValueError):
        AudioMetadata(format="wav", duration_seconds=EvilFloat())


def test_path_exact_bounded_and_id3_regular_only(tmp_path):
    ok = tmp_path / "a.mp3"
    ok.write_bytes(b"\xff\xfb" + b"\x00" * 20)
    assert audio_path_or_raise(ok) == ok
    assert audio_path_or_raise(str(ok)) == ok
    for bad in (EvilPath(), SECRET, "x" * 5000, "a\u202eb.mp3",
                "a\x00b.mp3", ""):
        with pytest.raises(ValueError):
            audio_path_or_raise(bad)
    assert read_id3_tag_bytes(ok)[:2] == b"\xff\xfb"
    with pytest.raises(ValueError):
        read_id3_tag_bytes(EvilPath())
    with pytest.raises(ValueError):
        read_id3_tag_bytes(tmp_path)


def test_wav_samples_exact_container_items_bounded():
    assert samples_to_wav_bytes([0.0, 0.5])
    assert samples_to_wav_bytes(np.zeros(4, dtype=np.float32))
    for bad in (EvilList([0.0]), [EvilFloat()], [10 ** 400],
                object()):
        with pytest.raises(ValueError):
            wav_samples_or_raise(bad)

    class EvilArr:
        @property
        def ndim(self):
            return 1

        @property
        def dtype(self):
            return type("D", (), {"kind": "f"})()

    with pytest.raises(ValueError):
        wav_samples_or_raise(EvilArr())
    # Snapshot: mutating the judged list cannot change the copy.
    src = [0.0, 0.5]
    judged = wav_samples_or_raise(src)
    src.append(0.9)
    assert list(judged) == [0.0, 0.5]


def test_metadata_facts_and_verdict_refill_judged(tmp_path,
                                                  monkeypatch):
    assert _num_fact(3)["text"] == "0x3"
    assert len(_num_fact(10 ** 400)["text"]) < 300
    assert _num_fact(EvilFloat())["kind"] == "other"
    secret_type = type(SECRET, (), {})
    assert SECRET not in str(_num_fact(secret_type()))

    mp3 = tmp_path / "a.mp3"
    mp3.write_bytes(b"\xff\xfb" + b"\x00" * 20)

    def fake_judge(method, params):
        if method == "dispatch":
            return {"action": "mp3"}
        return {"format": "mp3", "title": SECRET,
                "artist": "x" * 50000, "album": "ok"}

    monkeypatch.setattr(metadata_mod, "_judge", fake_judge)
    meta = metadata_mod.parse_audio_metadata(mp3)
    assert meta.title == "" and len(meta.artist) <= 10000
    assert meta.album == "ok"

    def evil_judge(method, params):
        return {"action": type("E", (str,), {
            "__eq__": lambda self, other: True})("x")}

    monkeypatch.setattr(metadata_mod, "_judge", evil_judge)
    with pytest.raises(ValueError):
        metadata_mod.parse_audio_metadata(mp3)


def test_playlist_direct_stock_and_verdict_judged(tmp_path,
                                                  monkeypatch):
    with pytest.raises(ValueError):
        Playlist(id=["x"], space_id="s", name="n",
                 created_at="2026")
    with pytest.raises(ValueError):
        Track(id="t", playlist_id="p", space_id="s",
              title=["x"])
    with pytest.raises(ValueError):
        Track(id="t", playlist_id="p", space_id="s", title="x",
              duration_seconds=math.nan)

    store = PlaylistStore(tmp_path / "p.db")
    playlist = store.create_playlist("s1", "n")
    with pytest.raises(ValueError):
        store.create_playlist("s1", SECRET)
    with pytest.raises(ValueError):
        store.add_track("s1", playlist.id, title="t",
                        artist=SECRET)
    conn = sqlite3.connect(tmp_path / "p.db")
    conn.execute("INSERT INTO music_playlists VALUES (?,?,?,?)",
                 ("bad1", "s1", sqlite3.Binary(b"\xff\xfe"),
                  "2026"))
    conn.execute(
        "INSERT INTO music_tracks VALUES (?,?,?,?,?,?,?,?,?,?)",
        ("bad2", playlist.id, "s1", sqlite3.Binary(b"\xff"),
         sqlite3.Binary(b"\xfe"), "", "nan-text", SECRET, "x" * 50000, 1))
    conn.commit()
    conn.close()
    playlists = store.list_playlists("s1")
    bad = [p for p in playlists if p.id == "bad1"][0]
    assert bad.name == ""
    tracks = store.list_tracks("s1", playlist.id)
    assert tracks[0].title == "" and tracks[0].artist == ""
    assert tracks[0].duration_seconds is None
    assert tracks[0].source_path == ""
    assert len(tracks[0].license_note) <= 10000

    # Tampered verdict position / unknown action never inserts.
    real_judge = playlists_mod._judge

    def fake_judge(space, phase, params):
        if phase == "add_track":
            return {"action": "add", "position": "evil"}
        return real_judge(space, phase, params)

    monkeypatch.setattr(playlists_mod, "_judge", fake_judge)
    with pytest.raises(ValueError):
        store.add_track("s1", playlist.id, title="t2")

    def fake_delete(space, phase, params):
        if phase == "delete":
            return {"deleted": "false", "cascade": "false"}
        return real_judge(space, phase, params)

    monkeypatch.setattr(playlists_mod, "_judge", fake_delete)
    with pytest.raises(ValueError):
        store.delete_playlist("s1", playlist.id)
    assert store.get_playlist("s1", playlist.id) is not None
