"""Participant-check-b guards: identity folding, empty-viewer gate,
row cap, stock responsible preservation."""
import unicodedata

import pytest


def test_rows_fold_identity_and_reject_role():
    from src.common.human_value import clean_participant_rows
    rec = {"participants": {
        "alice": {"said": [{"text": "a"}], "responsible": ["bob"]},
        "human:alice": {"said": [{"text": "b"}],
                        "responsible": ["human:bob"]},
        unicodedata.normalize("NFD", "café"): {"said": [{"text": "c"}]},
        unicodedata.normalize("NFC", "café"): {"said": [{"text": "d"}]},
        "role:admin": {"said": [{"text": "e"}]},
    }}
    rows = clean_participant_rows(rec)
    names = [r["name"] for r in rows]
    assert names.count("alice") == 1
    assert "human:alice" not in names and "role:admin" not in names
    alice = next(r for r in rows if r["name"] == "alice")
    assert alice["said_count"] == 2 and alice["responsible"] == ["bob"]
    assert names.count(unicodedata.normalize("NFC", "café")) == 1


def test_rows_capped_at_max_participants():
    from src.common.human_value import MAX_PARTICIPANTS, clean_participant_rows
    rec = {"participants": {f"p{i}": {"said": [{"text": "x"}]}
                            for i in range(500)}}
    assert len(clean_participant_rows(rec)) == MAX_PARTICIPANTS


def test_shared_participants_fold_and_reject_reserved():
    from src.common.chat_value import (
        shared_participant_names_or_none, shared_participants_or_empty)
    got = shared_participants_or_empty(
        ["bot", " human:bot ", unicodedata.normalize("NFD", "café"),
         unicodedata.normalize("NFC", "café"), "role:admin",
         "__unassigned__"])
    assert got == ["bot", unicodedata.normalize("NFC", "café")]
    assert shared_participant_names_or_none(["bot", "human:bot"]) == ["bot"]
    assert shared_participant_names_or_none(["role:admin"]) is None


@pytest.fixture()
def a2b(tmp_path, monkeypatch):
    monkeypatch.setenv("JARVIS_A2B_STATE_FILE", str(tmp_path / "s.json"))
    from src.gateway import a2b as mod
    return mod


def test_empty_viewer_cannot_read_unowned(a2b):
    a2b.record_turn("s1", "alice", "hello")
    viewer = type("V", (), {"is_root": False, "principal": ""})()
    assert a2b.session_participants("s1", viewer=viewer)["participants"] == []
    root = type("V", (), {"is_root": True, "principal": ""})()
    assert a2b.session_participants("s1", viewer=root)["participants"]


def test_write_folds_speaker_and_rejects_role_owner(a2b):
    a2b.record_turn("s2", "human:alice", "hi", owner="alice")
    a2b.record_turn("s2", "alice", "hi2", owner="human:alice")
    rows = a2b.session_participants("s2")["participants"]
    assert len(rows) == 1 and rows[0]["said_count"] == 2
    with pytest.raises(ValueError):
        a2b.record_turn("s3", "role:admin", "x", owner="alice")
    with pytest.raises(ValueError):
        a2b.record_turn("s3", "alice", "x", owner="role:admin")


def test_stock_responsible_not_wiped(a2b):
    a2b.record_turn("s4", "alice", "hi", owner="alice")
    state = a2b.load_state()
    person = state["participants"]["s4"]["participants"]["alice"]
    person["responsible"] = [f"r{i}" for i in range(60)]
    a2b.save_state(state)
    out = a2b.record_turn("s4", "alice", "new", owner="alice")
    assert out["responsible"] == [f"r{i}" for i in range(50)]
