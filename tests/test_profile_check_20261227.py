"""Profile-check 2026-12-27 guards: gateway profile API + pending/delete.

Residual after context-check (personal_context store judged) and
profile-sweep/check (Bot profile): the HTTP face str()-ified container
keys into stored reprs (secret included), store ValueErrors escaped as
500s, empty preference/fact silently "succeeded", written labels echoed
unbounded input, a bad pending row was consumed before validation, and
container delete keys crashed sqlite binding.
"""
from __future__ import annotations

import pytest
from fastapi import HTTPException

from src.ai.personal_context import PersonalContextManager
from src.gateway import profile as gp


@pytest.fixture()
def pcm(tmp_path, monkeypatch):
    manager = PersonalContextManager(db_path=str(tmp_path / "p.db"))
    monkeypatch.setattr(gp, "get_personal_context", lambda: manager)
    return manager


def _put(**kw):
    return gp.update_profile(gp.ProfileUpdate(**kw), principal="hughes")


def test_container_keys_refused_not_stored_as_repr(pcm):
    with pytest.raises(HTTPException) as exc:
        _put(preference={"key": {"api_key": "SECRET123"}, "value": "x"})
    assert exc.value.status_code == 422
    assert "SECRET123" not in str(exc.value.detail)
    with pytest.raises(HTTPException):
        _put(fact={"key": ["SECRET456"], "value": "y"})
    profile = pcm.get_profile("user-hughes")
    assert profile.preferences == {} and profile.facts == {}


def test_store_value_errors_are_422_not_500(pcm):
    for kw in (
        {"display_name": "x" * 600},
        {"interest": "   "},
        {"fact": {"key": "k" * 300, "value": "v"}},
        {"relationship": {"who": "bob", "relation": ""}},
        {"preference": {"key": "k", "value": "v", "confidence": "false"}},
    ):
        with pytest.raises(HTTPException) as exc:
            _put(**kw)
        assert exc.value.status_code == 422, kw


def test_empty_or_keyless_entries_not_fake_success(pcm):
    for kw in (
        {"preference": {}},
        {"preference": {"value": "nokey"}},
        {"fact": {"key": "", "value": "v"}},
        {"relationship": {"who": "", "relation": "friend"}},
    ):
        with pytest.raises(HTTPException) as exc:
            _put(**kw)
        assert exc.value.status_code == 422, kw


def test_written_labels_bounded_and_valid_write_still_works(pcm):
    result = _put(interest="i" * 100000, display_name="Hughes",
                  fact={"key": "city", "value": "Paris"})
    assert all(len(w) <= 600 for w in result["written"])
    assert "display_name" in result["written"]
    assert "fact:city" in result["written"]
    assert pcm.get_profile("user-hughes").facts["city"] == "Paris"


def test_bad_pending_row_not_consumed(pcm):
    pcm.propose_fact("user-hughes", "city", "Paris")
    pending = pcm.list_pending_facts("user-hughes")
    pcm._conn.execute(
        "UPDATE profile_pending_facts SET value_json='{bad' WHERE id=?",
        (pending[0]["id"],))
    pcm._conn.commit()
    assert pcm.approve_pending_fact("user-hughes", pending[0]["id"]) is None
    row = pcm._conn.execute(
        "SELECT status FROM profile_pending_facts WHERE id=?",
        (pending[0]["id"],)).fetchone()
    assert row[0] == "pending"
    assert "city" not in pcm.get_profile("user-hughes").facts


def test_garbage_delete_and_pending_ids_do_not_crash(pcm):
    assert pcm.delete_fact("user-hughes", {"a": 1}) is False
    assert pcm.delete_preference("user-hughes", ["k"]) is False
    assert pcm.approve_pending_fact("user-hughes", {"id": 1}) is None
    assert pcm.reject_pending_fact("user-hughes", "x" * 5000) is None
    with pytest.raises(HTTPException) as exc:
        gp.delete_profile_fact("k" * 5000, principal="hughes")
    assert exc.value.status_code == 422
