"""Participant-check 20261227 guard: participant residual faces."""
import json
import pytest
import src.gateway.a2b as a2b
from src.common.chat_value import (
    shared_participant_names_or_none, shared_participants_or_empty)
from src.common.human_value import clean_participant_rows

SECRET = "sk-proj-" + "A" * 40


@pytest.fixture()
def state_file(tmp_path, monkeypatch):
    path = tmp_path / "a2b_state.json"
    monkeypatch.setenv("JARVIS_A2B_STATE_FILE", str(path))
    monkeypatch.setenv("AUDIT_DB_PATH", str(tmp_path / "audit.db"))
    return path


def test_secret_and_bidi_participants_never_ride():
    rows = clean_participant_rows({"participants": {
        SECRET: {"said": [{"text": "hi"}], "responsible": ["ops"]},
        "alice": {"said": [{"text": SECRET}], "responsible": [SECRET, "ops"]},
        "bob\u202eevil": {"said": [{"text": "x\u202ey"}]},
    }})
    assert SECRET not in json.dumps(rows)
    assert [r["name"] for r in rows] == ["alice"]
    assert rows[0]["said_count"] == 0 and rows[0]["responsible"] == ["ops"]
    assert shared_participants_or_empty([SECRET, "bob"]) == ["bob"]
    assert shared_participant_names_or_none([SECRET]) is None
    assert shared_participant_names_or_none(["bob", "bob"]) == ["bob"]
    assert shared_participant_names_or_none(
        [f"bot{i}" for i in range(21)]) is None


def test_duplicate_participant_rows_merge():
    rows = clean_participant_rows({"participants": {
        "alice": {"said": [{"text": "a"}], "responsible": ["x"]},
        " alice ": {"said": [{"text": "b"}], "responsible": ["y", "x"]},
    }})
    assert len(rows) == 1
    assert rows[0]["said_count"] == 2 and rows[0]["last_said"] == "b"
    assert rows[0]["responsible"] == ["x", "y"]


def test_record_turn_owner_gate_and_caps(state_file):
    a2b.record_turn("s1", "alice", "hello", owner="alice")
    with pytest.raises(ValueError):
        a2b.record_turn("s1", "mallory", "injected")  # no owner
    a2b.record_turn("s2", "alice", "hi")  # unowned legacy/process
    with pytest.raises(ValueError):
        a2b.record_turn("s2", "mallory", "claim", owner="mallory")
    with pytest.raises(ValueError):
        a2b.record_turn("s3", SECRET, "hi", owner="alice")
    with pytest.raises(ValueError):
        a2b.record_turn("s3", "alice", SECRET, owner="alice")
    # speaker cap: 100 speakers ok, 101st new speaker refused
    for i in range(100):
        a2b.record_turn("cap", f"sp{i}", "x", owner="alice")
    with pytest.raises(ValueError):
        a2b.record_turn("cap", "sp100", "x", owner="alice")
    # existing speaker still records at cap
    assert a2b.record_turn("cap", "sp0", "again", owner="alice")
