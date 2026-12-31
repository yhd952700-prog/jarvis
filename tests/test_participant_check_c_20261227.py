"""Participant-check-c guards: shadow/reserved identity, split
secret, padded names, blank said, owner gate canonicalisation."""
import pytest


def test_reserved_spellings_never_participants():
    from src.common.chat_value import shared_bot_name_or_none
    from src.common.human_value import judged_participant_id, judged_responsible
    for name in ("principal:alice", "Principal:alice", "principal :alice",
                 "role\u00a0:admin", "global_legacy", "__unassigned__"):
        assert judged_participant_id(name) is None, name
        assert shared_bot_name_or_none(name) is None, name
    assert judged_responsible(["principal:alice"]) is None


def test_chat_participant_shadow_and_invisible():
    from src.common.chat_value import (
        shared_bot_name_or_none, shared_participant_names_or_none,
        shared_participants_or_empty, stored_shared_active_bot)
    assert shared_participants_or_empty(
        ["alice bob", "alice\u00a0bob", "alice  bob"]) == ["alice bob"]
    assert shared_participant_names_or_none(
        ["alice bob", "alice\u3000bob"]) == ["alice bob"]
    assert stored_shared_active_bot("alice\u00a0bob", ["alice bob"]) \
        == "alice bob"
    for name in ("alice\ufdd0", "alice\u034f", "alice\ufe0f",
                 "alice\U000e0100", "\u0301", "\u200d",
                 "sk- " + "a" * 40, "sk-\u00a0" + "a" * 40):
        assert shared_bot_name_or_none(name) is None, repr(name)
    assert shared_bot_name_or_none("a\u200cb") == "a\u200cb"


def test_shared_owner_canonical_and_secret():
    from src.common.chat_value import shared_owner_or_none
    assert shared_owner_or_none("alice\u00a0bob") == "alice bob"
    assert shared_owner_or_none("human:alice  bob") == "alice bob"
    assert shared_owner_or_none("__unassigned__") == "__unassigned__"
    for name in ("alice\ufdd0", "sk- " + "a" * 40, "principal:alice",
                 "global_legacy", "\u0301"):
        assert shared_owner_or_none(name) is None, repr(name)


def test_padded_legit_participant_name():
    from src.common.human_value import (
        judged_optional_participant_id, judged_participant_id)
    assert judged_participant_id(" " * 300 + "alice") == "alice"
    assert judged_optional_participant_id(" " * 300) == ""
    assert judged_participant_id(" " * 5000 + "alice") is None
    assert judged_participant_id("a" * 300) is None


def test_blank_said_never_counts_or_overwrites():
    from src.common.human_value import clean_participant_rows
    rows = clean_participant_rows({"participants": {"alice": {"said": [
        {"text": "ok"}, {"text": "  "}, {"text": ""}]}}})
    assert rows[0]["said_count"] == 1
    assert rows[0]["last_said"] == "ok"


@pytest.fixture()
def a2b(tmp_path, monkeypatch):
    monkeypatch.setenv("JARVIS_A2B_STATE_FILE", str(tmp_path / "s.json"))
    from src.gateway import a2b as mod
    return mod


def test_shadow_stock_owner_matches_canonical_owner(a2b):
    a2b.record_turn("s1", "alice bob", "hi", owner="alice bob")
    state = a2b.load_state()
    state["participants"]["s1"]["owner"] = "alice\u00a0bob"
    a2b.save_state(state)
    out = a2b.record_turn("s1", "alice bob", "again", owner="alice bob")
    assert out["said_count"] == 2
    viewer = type("V", (), {"is_root": False,
                            "principal": "alice bob"})()
    rows = a2b.session_participants("s1", viewer=viewer)["participants"]
    assert rows and rows[0]["name"] == "alice bob"


def test_reserved_stock_owner_not_continuable_by_name(a2b):
    a2b.record_turn("s2", "alice", "hi", owner="alice")
    state = a2b.load_state()
    state["participants"]["s2"]["owner"] = "principal:alice"
    a2b.save_state(state)
    # Zero-account local owner is root by design, so the name
    # gate is probed via no-owner continuation + non-root read.
    with pytest.raises(ValueError):
        a2b.record_turn("s2", "alice", "x")
    viewer = type("V", (), {"is_root": False, "principal": "alice"})()
    assert a2b.session_participants(
        "s2", viewer=viewer)["participants"] == []
