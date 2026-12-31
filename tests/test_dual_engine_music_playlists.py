"""Dual-engine 302nd batch A: music playlists
judgement sole authority is the TS core
(music.playlists)."""
import pytest

from src.music.playlists import PlaylistStore


def test_contract_registered():
    from src.dual_engine import music_playlists_judgement as contract
    from src.dual_engine.protocol import METHOD_SCHEMAS

    assert "music.playlists" in METHOD_SCHEMAS
    assert frozenset({"music_playlists"}) == contract.METHODS


def test_space_and_name_gates(tmp_path):
    store = PlaylistStore(tmp_path / "music.sqlite3")
    with pytest.raises(ValueError, match="space_id is required"):
        store.create_playlist("  ", "Mix")
    with pytest.raises(ValueError, match="playlist name is required"):
        store.create_playlist("space-a", "  ")
    # Space gate precedes the name gate.
    with pytest.raises(ValueError, match="space_id is required"):
        store.create_playlist("", "")
    made = store.create_playlist(" space-a ", "  Mix  ")
    assert made.space_id == "space-a"
    assert made.name == "Mix"


def test_list_get_delete_space_isolation(tmp_path):
    store = PlaylistStore(tmp_path / "music.sqlite3")
    a = store.create_playlist("space-a", "A")
    store.create_playlist("space-b", "B")
    assert [p.id for p in store.list_playlists("space-a")] == [a.id]
    assert store.get_playlist("space-b", a.id) is None
    store.add_track("space-a", a.id, title="Song")
    assert store.delete_playlist("space-b", a.id) is False
    assert len(store.list_tracks("space-a", a.id)) == 1
    assert store.delete_playlist("space-a", a.id) is True
    # Cascade removed the tracks with the playlist.
    assert store.list_tracks("space-a", a.id) == []
    assert store.delete_playlist("space-a", a.id) is False


def test_add_track_gates_and_position_order(tmp_path):
    store = PlaylistStore(tmp_path / "music.sqlite3")
    a = store.create_playlist("space-a", "A")
    with pytest.raises(ValueError, match="track title is required"):
        store.add_track("space-a", "missing", title=" ")
    with pytest.raises(KeyError, match="playlist not found"):
        store.add_track("space-a", "missing", title="Song")
    with pytest.raises(KeyError, match="playlist not found"):
        store.add_track("space-b", a.id, title="Song")
    first = store.add_track("space-a", a.id, title=" One ")
    second = store.add_track("space-a", a.id, title="Two")
    assert first.title == "One"
    assert [t.id for t in store.list_tracks("space-a", a.id)] == [
        first.id, second.id]
    assert store.list_tracks("space-b", a.id) == []
