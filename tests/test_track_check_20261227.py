"""track-check guards: cap invisible-success, tampered position,
padded duplicate identity, schema/index raw sqlite leak, mutation."""
import sqlite3
from dataclasses import FrozenInstanceError

import pytest

from src.music import playlists as playlists_mod
from src.music.playlists import PlaylistStore, Track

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


def _seed_tracks(store, playlist_id, rows):
    conn = sqlite3.connect(store.path)
    conn.executemany(
        "INSERT INTO music_tracks VALUES (?,?,?,?,?,?,?,?,?,?)",
        rows)
    conn.commit()
    conn.close()


def test_add_beyond_cap_refused_not_invisible_success(store):
    made = store.create_playlist("s1", "n")
    _seed_tracks(store, made.id, [
        (f"t{i}", made.id, "s1", "t", "", "", None, "", "", i)
        for i in range(10000)])
    with pytest.raises(ValueError):
        store.add_track("s1", made.id, title="invisible")
    assert len(store.list_tracks("s1", made.id)) == 10000
    conn = sqlite3.connect(store.path)
    conn.executemany(
        "INSERT INTO music_playlists VALUES (?,?,?,?)",
        [(f"p{i}", "big", "n", "2026") for i in range(10000)])
    conn.commit()
    conn.close()
    with pytest.raises(ValueError):
        store.create_playlist("big", "one-too-many")


def test_tampered_position_and_padded_duplicate_identity(store):
    made = store.create_playlist("s1", "n")
    _seed_tracks(store, made.id, [
        ("good", made.id, "s1", "good", "", "", None, "", "", 5),
        ("neg", made.id, "s1", "neg", "", "", None, "", "", -999),
        ("txt", made.id, "s1", "txt", "", "", None, "", "", "aaa"),
        ("flt", made.id, "s1", "flt", "", "", None, "", "", 0.5),
        (" x ", made.id, "s1", "padded", "", "", None, "", "", 6),
        ("x", made.id, "s1", "plainx", "", "", None, "", "", 7),
    ])
    listed = store.list_tracks("s1", made.id)
    assert [(t.id, t.title) for t in listed] == [
        ("good", "good"), ("x", "padded")]


def test_schema_extra_column_and_unique_index_refused(
        tmp_path, monkeypatch):
    monkeypatch.setattr(playlists_mod, "_judge", _fake_judge)
    store = PlaylistStore(tmp_path / "a.db")
    made = store.create_playlist("s1", "n")
    conn = sqlite3.connect(store.path)
    conn.execute(
        "ALTER TABLE music_tracks ADD COLUMN extra TEXT "
        "NOT NULL DEFAULT 'x'")
    conn.commit()
    conn.close()
    with pytest.raises(ValueError):
        PlaylistStore(store.path)
    store2 = PlaylistStore(tmp_path / "b.db")
    made2 = store2.create_playlist("s1", "n")
    store2.add_track("s1", made2.id, title="same")
    conn = sqlite3.connect(store2.path)
    conn.execute(
        "CREATE UNIQUE INDEX evil_uq ON music_tracks(title)")
    conn.commit()
    conn.close()
    with pytest.raises(ValueError):
        PlaylistStore(store2.path)
    assert made.id and made2.id


def test_write_sqlite_error_neutral_not_raw(store):
    made = store.create_playlist("s1", "n")
    conn = sqlite3.connect(store.path)
    # CHECK-bearing replacement is schema tamper the column
    # check cannot see; the write must refuse neutrally.
    conn.execute("DROP TABLE music_tracks")
    conn.execute(
        "CREATE TABLE music_tracks (id TEXT PRIMARY KEY, "
        "playlist_id TEXT NOT NULL, space_id TEXT NOT NULL, "
        "title TEXT NOT NULL CHECK(title <> 'boom'), "
        "artist TEXT NOT NULL DEFAULT '', "
        "album TEXT NOT NULL DEFAULT '', duration_seconds REAL, "
        "source_path TEXT NOT NULL DEFAULT '', "
        "license_note TEXT NOT NULL DEFAULT '', "
        "position INTEGER NOT NULL DEFAULT 0)")
    conn.commit()
    conn.close()
    with pytest.raises(ValueError) as ei:
        store.add_track("s1", made.id, title="boom")
    assert "CHECK" not in str(ei.value)


def test_track_frozen_and_text_canonical(store):
    made = store.create_playlist("s1", "n")
    track = store.add_track(
        "s1", made.id, title="  hi  ", artist="   ",
        album=" a ", source_path="  /tmp/x  ",
        license_note="  note ")
    assert (track.title, track.artist, track.album,
            track.source_path, track.license_note) == (
                "hi", "", "a", "/tmp/x", "note")
    with pytest.raises(FrozenInstanceError):
        track.title = SECRET
    direct = Track(id=" t1 ", playlist_id=" p1 ", space_id=" s1 ",
                   title="  direct  ", artist="  a  ")
    assert (direct.id, direct.title, direct.artist) == (
        "t1", "direct", "a")
