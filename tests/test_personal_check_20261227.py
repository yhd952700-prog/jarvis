"""Personal-check 2026-12-27: residual shadow/invisible/consistency.

Reserved spellings stored as key/who/source/display identities,
joiner-suffix and Mongolian-VS shadow principals, separator-split
secret keys, colon-principal clear prefix deleting another
principal's kernel copies, stock shadow key/kind/status rows
invisible or unresolvable, canonical duplicates second-wins /
list duplicates, garbage-prefix shadowing past LIMIT 1000,
summarize(max_items=0) empty headings, unbounded padded items,
garbage source provenance, stats counting garbage rows.
"""
import sqlite3
import time

import pytest

from src.ai.personal_context import PersonalContextManager
from src.common.context_value import judged_principal_id, judged_text_or_none


class _FakeKernel:
    def __init__(self):
        self.stored = {}
        self.deleted_keys = []
        self.deleted_prefixes = []

    def store(self, key, value, tier=None, scope=None, tags=None,
              space_id=None):
        self.stored[key] = value

    def delete_by_key(self, key, space_id=None):
        self.deleted_keys.append(key)
        return 1 if self.stored.pop(key, None) is not None else 0

    def delete_by_key_prefix(self, prefix, space_id=None):
        self.deleted_prefixes.append(prefix)
        hits = [k for k in self.stored if k.startswith(prefix)]
        for k in hits:
            del self.stored[k]
        return len(hits)


@pytest.fixture
def manager(tmp_path):
    fake = _FakeKernel()
    mgr = PersonalContextManager(
        db_path=str(tmp_path / "pc.db"), memory_kernel=fake)
    mgr.fake = fake
    mgr.db = str(tmp_path / "pc.db")
    return mgr


def _stock(mgr, sql, rows):
    conn = sqlite3.connect(mgr.db)
    conn.executemany(sql, rows)
    conn.commit()
    conn.close()


def test_reserved_identity_and_source_vocab(manager):
    for bad in ("role:admin", "global_legacy", "__unassigned__",
                "ｒｏｌｅ：admin", "human:alice", "principal:bob"):
        with pytest.raises(ValueError):
            manager.record_fact("alice", bad, "x")
        with pytest.raises(ValueError):
            manager.add_relationship("alice", bad, "friend")
        with pytest.raises(ValueError):
            manager.set_display_name("alice", bad)
    # Descriptive text mentioning a reserved word stays.
    manager.add_interest("alice", "human: a history topic")
    assert manager.get_profile("alice").interests
    pref = manager.set_preference("alice", "theme", "dark",
                                  source="banana")
    assert pref.source == "explicit"
    pref = manager.set_preference("alice", "lang", "en",
                                  source="ｉｎｆｅｒｒｅｄ")
    assert pref.source == "inferred"
    assert manager.get_preference("alice", "lang").source == "inferred"


def test_joiner_filler_shadow_and_split_secret(manager):
    assert judged_principal_id("alice\u200d") == ""
    assert judged_principal_id("\u200calice") == ""
    assert judged_principal_id("alice\u180b") == ""
    assert judged_text_or_none("city\u200d", 256) is None
    assert judged_text_or_none("\u200dcity", 256) is None
    # Internal joiner in a real script / emoji sequence stays.
    assert judged_text_or_none("می\u200cخواهم", 512)
    assert judged_text_or_none("👩\u200d💻", 512)
    assert judged_text_or_none("s-k-" + "A" * 40, 512) is None
    with pytest.raises(ValueError):
        manager.record_fact("alice", "s-k-" + "A" * 40, "x")


def test_colon_principal_clear_is_scoped(manager):
    manager.record_fact("alice:bob", "city", "Paris")
    manager.record_fact("alice", "city", "Rome")
    manager.clear("alice")
    assert manager.get_fact("alice:bob", "city") == "Paris"
    assert any("Paris" == v for v in manager.fake.stored.values())
    assert not any(v == "Rome" for v in manager.fake.stored.values())
    # Exact delete of a colon principal/key still reaches kernel.
    manager.delete_fact("alice:bob", "city")
    assert not any(v == "Paris" for v in manager.fake.stored.values())


def test_stock_shadow_rows_dup_first_wins(manager):
    now = time.time()
    _stock(manager,
           "INSERT OR REPLACE INTO profile_facts VALUES (?,?,?,?,?)",
           [("carol", "city", '"Paris"', "explicit", now),
            ("carol", "ｃｉｔｙ", '"London"', "explicit", now),
            ("carol", "ｊｏｂ", '"dev"', "explicit", now)])
    _stock(manager,
           "INSERT OR IGNORE INTO profile_lists VALUES (?,?,?)",
           [("carol", "interest", "music"),
            ("carol", "interest", "ｍｕｓｉｃ"),
            ("carol", "ｉｎｔｅｒｅｓｔ", "shadowkind")])
    _stock(manager,
           "INSERT OR REPLACE INTO profile_relationships VALUES (?,?,?)",
           [("carol", "Dave", "friend"),
            ("carol", "Ｄａｖｅ", "enemy")])
    _stock(manager,
           "INSERT INTO profile_pending_facts VALUES (?,?,?,?,?,?,?)",
           [("ｐｅｎｄ１", "carol", "lang", '"en"', "assistant",
             now, "ｐｅｎｄｉｎｇ")])
    assert manager.get_facts("carol") == {"city": "Paris", "job": "dev"}
    assert manager.get_fact("carol", "job") == "dev"
    profile = manager.get_profile("carol")
    assert profile.interests == ["music", "shadowkind"]
    assert profile.relationships == {"Dave": "friend"}
    assert manager.suggest_context("carol", "music") == ["关注领域 music"]
    pending = manager.list_pending_facts("carol")
    assert [p["key"] for p in pending] == ["lang"]
    assert manager.approve_pending_fact("carol", "pend1")["status"] \
        == "approved"
    assert manager.get_fact("carol", "lang") == "en"
    # Shadow stock row is deletable by its canonical key.
    assert manager.delete_fact("carol", "job") is True
    assert manager.get_fact("carol", "job") is None


def test_garbage_prefix_and_stats_and_summarize_zero(manager):
    now = time.time()
    _stock(manager,
           "INSERT OR IGNORE INTO profile_facts VALUES (?,?,?,?,?)",
           [("dave", "sk-" + "A" * 36 + f"{i:04d}", '"x"',
             "explicit", now) for i in range(1005)]
           + [("dave", "zebra", '"real"', "explicit", now)])
    _stock(manager,
           "INSERT OR IGNORE INTO profile_lists VALUES (?,?,?)",
           [("dave", "interest", "sk-" + "B" * 36 + f"{i:04d}")
            for i in range(1005)]
           + [("dave", "interest", "zebra")])
    assert manager.get_facts("dave") == {"zebra": "real"}
    assert manager.get_profile("dave").interests == ["zebra"]
    assert manager.stats("dave") == {
        "preferences": 0, "facts": 1, "list_items": 1,
        "relationships": 0}
    assert manager.summarize("dave", max_items=0) == ""


def test_unbounded_padded_item_refused(manager):
    with pytest.raises(ValueError):
        manager.add_interest("erin", " " * 2_000_000 + "music")
    manager.add_interest("erin", "  music  ")
    assert manager.get_profile("erin").interests == ["music"]
