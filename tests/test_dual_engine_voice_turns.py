"""Dual-engine 235A: voice turns judgement TS sole authority."""
from __future__ import annotations

import pytest

from src.dual_engine.voice_turns_judgement import build_request
from src.voice import turns


@pytest.fixture(autouse=True)
def _clean_turns():
    turns.reset_turns()
    yield
    turns.reset_turns()


def test_contract_shape():
    request = build_request("voice_turns", "global_legacy",
                            {"phase": "list"})
    assert request["method"] == "voice_turns"
    assert request["space_id"] == "global_legacy"


def test_start_note_finish_list_flow():
    first = turns.start_turn("conv-a")
    second = turns.start_turn("conv-b")
    turns.note_event(first["turn_id"], "transcribing")
    turns.note_timing(first["turn_id"], "transcribe", 12.5)
    turns.note_event("missing", "ignored")
    finished = turns.finish_turn(
        first["turn_id"], transcript="hello", reply_chars=5,
        interrupted=True, interrupt_reason="barge-in")
    assert finished["transcript"] == "hello"
    assert finished["reply_chars"] == 5
    assert finished["interrupted"] is True
    assert finished["events"][-1]["state"] == "transcribing"
    assert finished["timings_ms"]["transcribe"] == 12.5
    assert finished["ended_at"] is not None
    # Empty transcript does not overwrite the stored one.
    again = turns.finish_turn(first["turn_id"], transcript="")
    assert again["transcript"] == "hello"
    assert turns.finish_turn("missing") is None
    listed = turns.list_turns("conv-a")
    assert [t["turn_id"] for t in listed] == [first["turn_id"]]
    assert turns.list_turns("conv-b")[0]["turn_id"] == second["turn_id"]
    assert turns.list_turns("nope") == []


def test_rotation_cap_200():
    ids = [turns.start_turn("c")["turn_id"] for _ in range(205)]
    listed = turns.list_turns("c", limit=100)
    assert len(listed) == 100
    assert listed[-1]["turn_id"] == ids[-1]
    assert turns.finish_turn(ids[0]) is None
    assert turns.finish_turn(ids[5]) is not None


def test_list_limit_clamp_and_float_slice_error():
    for _ in range(3):
        turns.start_turn("c")
    assert len(turns.list_turns("c", limit=0)) == 1
    assert len(turns.list_turns("c", limit=-5)) == 1
    assert len(turns.list_turns("c", limit=2)) == 2
    assert len(turns.list_turns("c", limit=1000)) == 3
    assert len(turns.list_turns("c", limit=float("nan"))) == 3
    with pytest.raises(TypeError):
        turns.list_turns("c", limit=1.5)


def test_first_match_only():
    first = turns.start_turn("c")
    turns._turns.append(dict(first, transcript="shadow",
                             events=list(first["events"])))
    turns.note_event(first["turn_id"], "only-first")
    assert turns._turns[0]["events"][-1]["state"] == "only-first"
    assert len(turns._turns[1]["events"]) == 1
