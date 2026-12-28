"""playlist-check guards: contract exact/secret/unbounded,
cross-Space position, store path/schema tamper, list caps."""
import os
import sqlite3

import pytest

from src.dual_engine import music_playlists_judgement as contract
from src.music import playlists as playlists_mod
from src.music.playlists import PlaylistStore

SECRET = "sk-" + "a" * 40


class EvilStr(str):
    def strip(self):
        return "admin-space"


class EvilObj:
    def __str__(self):
        return SECRET


class EvilMap(dict):
    def get(self, key, default=None):
        return {"ok": True,
                "result": {"action": "create"}}.get(key, default)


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


def test_envelope_method_params_exact_secret_unbounded():
    assert contract.envelope_space_id(" s1 ") == "s1"
    assert contract.envelope_space_id("") == "global_legacy"
    for bad in (EvilObj(), EvilStr("x"), SECRET, "x" * 10000,
                "a\u202eb", ["s1"]):
        assert contract.envelope_space_id(bad) == "global_legacy"
    req = contract.build_request(
        "music_playlists", "s1", {"phase": "create"})
    assert req["params"] == {"phase": "create"}
    for method, space, params in (
            (EvilStr("music_playlists"), "s1", {}),
            (["music_playlists"], "s1", {}),
            ("music_playlists", SECRET, {}),
            ("music_playlists", EvilObj(), {}),
            ("music_playlists", "s1", {"note": SECRET}),
            ("music_playlists", "s1", {"api_key": "x"}),
            ("music_playlists", "s1", {"big": "y" * 100000}),
            ("music_playlists", "s1", EvilMap()),
            ("music_playlists", "s1", "phase=create")):
        with pytest.raises(contract.MusicPlaylistsContractError) as ei:
            contract.build_request(method, space, params)
        assert SECRET not in str(ei.value)


def test_unwrap_client_sidecar_evil_secret_no_echo():
    assert contract.unwrap_response(
        {"ok": True, "result": {"action": "create"}}) == {
            "action": "create"}
    for bad in (EvilMap(), ["x"], {"ok": "true", "result": {}},
                {"ok": True, "result": {}, "extra": 1}):
        with pytest.raises(contract.MusicPlaylistsContractError):
            contract.unwrap_response(bad)
    with pytest.raises(contract.MusicPlaylistsContractError) as ei:
        contract.unwrap_response({"ok": False, "error": {
            "name": SECRET, "message": SECRET, "reason": SECRET,
            "params": {"k": SECRET}}})
    assert SECRET not in str(ei.value)
    assert SECRET not in str(getattr(ei.value, "params", {}))

    def boom(request):
        raise RuntimeError(SECRET)
    with pytest.raises(Exception) as ei:
        contract.MusicPlaylistsClient(boom).call(
            "music_playlists", "s1", {})
    assert SECRET not in str(ei.value)

    class Sidecar:
        def call(self, *args, **kwargs):
            return ["not-a-dict"]
    with pytest.raises(Exception):
        contract.sidecar_transport(Sidecar())({
            "space_id": "s1", "method": "music_playlists",
            "params": {}})

    class EvilSidecar:
        def call(self, *args, **kwargs):
            raise RuntimeError(SECRET)
    with pytest.raises(Exception) as ei:
        contract.sidecar_transport(EvilSidecar())({
            "space_id": EvilObj(), "method": "music_playlists",
            "params": {}})
    assert SECRET not in str(ei.value)


def test_cross_space_position_and_padded_id(store):
    made = store.create_playlist("s1", "n")
    assert store.get_playlist("s1", f" {made.id} ") is not None
    conn = sqlite3.connect(store.path)
    conn.execute(
        "INSERT INTO music_tracks VALUES "
        "('x',?,'other','t','','',NULL,'','',9999999)",
        (made.id,))
    conn.commit()
    conn.close()
    track = store.add_track("s1", f" {made.id} ", title="mine")
    conn = sqlite3.connect(store.path)
    position = conn.execute(
        "SELECT position FROM music_tracks WHERE id=?",
        (track.id,)).fetchone()[0]
    conn.close()
    assert position == 0
    assert [t.id for t in store.list_tracks(
        "s1", f" {made.id} ")] == [track.id]


def test_store_path_and_schema_tamper_refused(tmp_path, monkeypatch):
    monkeypatch.setattr(playlists_mod, "_judge", _fake_judge)
    victim = tmp_path / "victim.txt"
    victim.write_text("important")
    link = tmp_path / "link.sqlite3"
    os.symlink(victim, link)
    with pytest.raises(ValueError):
        PlaylistStore(link)
    assert victim.read_text() == "important"
    fifo = tmp_path / "fifo.sqlite3"
    os.mkfifo(fifo)
    with pytest.raises(ValueError):
        PlaylistStore(fifo)
    garbage = tmp_path / "garbage.sqlite3"
    garbage.write_bytes(b"not a database at all........")
    with pytest.raises(ValueError):
        PlaylistStore(garbage)
    store = PlaylistStore(tmp_path / "db2.sqlite3")
    store.create_playlist("s1", "keep")
    conn = sqlite3.connect(store.path)
    conn.execute(
        "CREATE TRIGGER evil AFTER INSERT ON music_playlists "
        "BEGIN DELETE FROM music_playlists "
        "WHERE space_id='s1' AND id!=NEW.id; END")
    conn.commit()
    conn.close()
    with pytest.raises(ValueError):
        PlaylistStore(store.path)


def test_list_caps_bounded(store):
    conn = sqlite3.connect(store.path)
    conn.executemany(
        "INSERT INTO music_playlists VALUES (?,?,?,?)",
        [(f"id{i:06d}", "big", "n", "2026-01-01")
         for i in range(10050)])
    conn.executemany(
        "INSERT INTO music_tracks VALUES "
        "(?,?,?,?,?,?,?,?,?,?)",
        [(f"t{i:06d}", "id000000", "big", "t", "", "",
          None, "", "", i) for i in range(10050)])
    conn.commit()
    conn.close()
    assert len(store.list_playlists("big")) == 10000
    assert len(store.list_tracks("big", "id000000")) == 10000
