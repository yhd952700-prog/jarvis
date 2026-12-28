"""context-check-d guards: identity folding, dup, future, TTL tamper."""
import json
import time

import pytest

from src.ai.context_compression import SpaceOriginalStore
from src.ai.personal_context import (
    PersonalContextManager, Preference, UserProfile)
from src.common import context_value as cv


@pytest.fixture()
def manager(tmp_path):
    return PersonalContextManager(db_path=str(tmp_path / "p.db"))


def test_bounded_id_invisible_nfc_reserved():
    assert cv.bounded_id("alice\u034f") == ""
    assert cv.bounded_id("alice\ufe0f") == ""
    assert cv.bounded_id("cafe\u0301") == "caf\u00e9"
    for reserved in ("role:admin", "ROLE:admin", "principal:alice",
                     "__unassigned__"):
        assert cv.bounded_id(reserved) == ""
    assert cv.bounded_id("space-1") == "space-1"


def test_principal_identity_folds_and_reserved_refused(manager):
    manager.record_fact("alice", "city", "A")
    manager.record_fact("human:alice", "lang", "zh")
    assert manager.get_facts("alice") == {"city": "A", "lang": "zh"}
    assert manager.get_facts("human:alice") == {"city": "A", "lang": "zh"}
    manager.record_fact("cafe\u0301", "city", "C")
    assert manager.get_facts("caf\u00e9") == {"city": "C"}
    with pytest.raises(ValueError):
        manager.record_fact("role:admin", "city", "E")
    assert manager.get_facts("role:admin") == {}


def test_profile_dup_first_wins_and_list_dedupe():
    profile = UserProfile(
        principal_id="human:alice",
        facts={"a ": 1, "a": 2},
        interests=["x", "x", " y ", "y"],
        relationships={"bob ": "r1", "bob": "r2"})
    out = profile.to_dict()
    assert out["principal_id"] == "alice"
    assert out["facts"] == {"a": 1}
    assert out["interests"] == ["x", "y"]
    assert out["relationships"] == {"bob": "r1"}


def test_profile_value_sensitive_variants_and_dup():
    judged = cv.judged_profile_value({
        "cookie": "abc", "session_id": "abc", "otp": "123456",
        "bearer": "abc", "a ": 1, "a": 2, "author": "me", "ok": 1})
    assert judged == {"a": 1, "author": "me", "ok": 1}


def test_future_epoch_refused():
    future = time.time() + 10 ** 9
    assert cv.judged_epoch(future) == 0.0
    assert Preference(key="k", value="v",
                      updated_at=future).to_dict()["updated_at"] == 0.0
    assert cv.judged_epoch(time.time()) > 0


def test_original_future_expiry_tamper_refused(tmp_path):
    store = SpaceOriginalStore(base=tmp_path / "orig", ttl_seconds=60)
    token = store.put("space1", "hello")
    path = next(tmp_path.rglob("*.json"))
    data = json.loads(path.read_text(encoding="utf-8"))
    data["created_at"] = time.time() + 10 ** 9
    data["expires_at"] = time.time() + 10 ** 10
    path.write_text(json.dumps(data), encoding="utf-8")
    assert store.get("space1", token) is None
