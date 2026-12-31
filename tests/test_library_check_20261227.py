"""library-check guards: metadata mutation, id control chars,
padded stock identity split, tampered column-type fake success."""
import sqlite3
from dataclasses import FrozenInstanceError

import pytest

from src.music import playlists as playlists_mod
from src.music.metadata import AudioMetadata
from src.music.playlists import Playlist, PlaylistStore, Track

SECRET = "sk-" + "a" * 40


def _fake_judge(space, phase, params):
    if phase == "space":
        return {"action": "ok" if space else "raise_space"}
    if phase == "create":
        return {"action": "create"}
    if phase == "add_track":
        return {"action": "add", "position": 0
                if params["max_position"] is None
                else params["max_position"] + 1}
    if phase == "delete":
        return {"deleted": params["rowcount"] > 0,
                "cascade": params["rowcount"] > 0}
    raise AssertionError(phase)


@pytest.fixture()
def store(tmp_path, monkeypatch):
    monkeypatch.setattr(playlists_mod, "_judge", _fake_judge)
    return PlaylistStore(tmp_path / "db.sqlite3")


def test_metadata_frozen_and_canonical():
    meta = AudioMetadata(format=" wav ", title="  song  ",
                         artist="  a  ", album="  b  ")
    assert (meta.format, meta.title, meta.artist, meta.album) == \
        ("wav", "song", "a", "b")
    with pytest.raises(FrozenInstanceError):
        meta.title = SECRET
    with pytest.raises(FrozenInstanceError):
        meta.channels = "evil"


def test_identity_control_whitespace_refused():
    with pytest.raises(ValueError):
        Playlist(id="a\nb", space_id="s", name="n",
                 created_at="2026")
    with pytest.raises(ValueError):
        Track(id="a\tb", playlist_id="p", space_id="s", title="t")
    with pytest.raises(ValueError):
        Playlist(id="a b", space_id="s", name="n",
                 created_at="2026")


def test_padded_stock_identity_reachable(store):
    conn = sqlite3.connect(store.path)
    conn.execute(
        "INSERT INTO music_playlists VALUES (' p1 ','s1','n','2026')")
    conn.execute(
        "INSERT INTO music_tracks VALUES "
        "('t1',' p1 ','s1','song','','',NULL,'','',0)")
    conn.execute(
        "INSERT INTO music_playlists VALUES ('p2',' s2 ','n','2026')")
    conn.commit()
    conn.close()
    assert [p.id for p in store.list_playlists("s1")] == ["p1"]
    got = store.get_playlist("s1", "p1")
    assert got is not None and got.id == "p1"
    assert [t.title for t in store.list_tracks("s1", "p1")] == ["song"]
    assert [p.id for p in store.list_playlists("s2")] == ["p2"]
    # Cross-Space stays closed for padded rows too.
    assert store.get_playlist("s2", "p1") is None
    assert store.list_tracks("s2", "p1") == []
    added = store.add_track("s1", "p1", title="second")
    assert added.playlist_id == "p1"
    assert [t.title for t in store.list_tracks("s1", "p1")] == \
        ["song", "second"]
    assert store.delete_playlist("s1", "p1") is True
    assert store.list_playlists("s1") == []
    assert store.list_tracks("s1", "p1") == []


def test_tampered_column_types_refused(tmp_path, monkeypatch):
    monkeypatch.setattr(playlists_mod, "_judge", _fake_judge)
    path = tmp_path / "tamper.sqlite3"
    conn = sqlite3.connect(path)
    conn.execute(
        "CREATE TABLE music_playlists (id TEXT PRIMARY KEY, "
        "space_id INTEGER NOT NULL, name TEXT NOT NULL, "
        "created_at TEXT NOT NULL)")
    conn.execute(
        "CREATE TABLE music_tracks (id TEXT PRIMARY KEY, "
        "playlist_id TEXT NOT NULL, space_id TEXT NOT NULL, "
        "title TEXT NOT NULL, artist TEXT NOT NULL DEFAULT '', "
        "album TEXT NOT NULL DEFAULT '', duration_seconds REAL, "
        "source_path TEXT NOT NULL DEFAULT '', "
        "license_note TEXT NOT NULL DEFAULT '', "
        "position TEXT NOT NULL DEFAULT 0)")
    conn.commit()
    conn.close()
    with pytest.raises(ValueError):
        PlaylistStore(path)
