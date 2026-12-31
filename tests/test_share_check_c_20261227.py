"""Share-check-c 2026-12-27: list/get consistency, owner judgement."""
import unicodedata

import pytest

from src.ai.conversation_store import ConversationStore, ConversationStoreError
from src.common.chat_value import shared_owner_or_none
from src.gateway import shared_threads as st


@pytest.fixture()
def store(tmp_path):
    return ConversationStore(str(tmp_path / "c.db"))


def test_list_sees_shadow_owner_spellings_like_get(store):
    variants = [
        unicodedata.normalize("NFD", "café"),
        "alice\u2003bob", "alice\u2009bob", "alice\u202fbob",
        "alice\u1680bob", "alice\u205fbob",
    ]
    for i, owner in enumerate(variants):
        t = store.create_shared_thread(f"t{i}", ["botA"], owner="x")
        store._conn.execute(
            "UPDATE shared_threads SET owner=? WHERE thread_id=?",
            (owner, t["thread_id"]))
    store._conn.commit()
    canon = [shared_owner_or_none(v) for v in variants]
    listed = {t["title"] for t in store.list_shared_threads(canon)}
    assert listed == {f"t{i}" for i in range(len(variants))}


def test_garbage_owner_quarantine_contract_kept(store):
    # Thread-check-b judged contract: garbage/absent owner lands
    # in the root-only quarantine, never as an identity.
    for owner in ("role:admin", "sk-" + "a" * 30, 123, ["alice"], ""):
        assert store.create_shared_thread(
            "g", ["botA"], owner=owner)["owner"] == "__unassigned__"


def test_pure_punctuation_participant_and_owner_rejected(store):
    with pytest.raises(ConversationStoreError):
        store.create_shared_thread("p", ["!!!"], owner="alice")
    assert store.create_shared_thread(
        "p", ["botA"], owner="!!!")["owner"] == "__unassigned__"
    # Symbol/emoji bot names keep working.
    t = store.create_shared_thread("p", ["★"], owner="alice")
    assert t["participants"] == ["★"]


def test_space_gate_checks_all_create_names_over_cap(monkeypatch):
    seen = []
    import src.gateway.space_guard as sg
    monkeypatch.setattr(
        sg, "agent_name_space_member_ok",
        lambda pr, name, is_root=False: seen.append(name) or True)
    monkeypatch.setattr(sg, "principal_is_root", lambda pr: False)
    names = [f"bot{i}" for i in range(21)]
    # Over-cap create is the store's 400, not a space-gate 404:
    # every name is still space-checked.
    assert st._participants_space_ok("alice", names, False,
                                     max_participants=1000) is True
    assert seen == names
