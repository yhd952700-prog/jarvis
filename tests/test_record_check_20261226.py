"""Record check 2026-12-26: space record judgement surfaces.

登记: docs/RECORD-CHECK-20261226.md
"""
from __future__ import annotations

import json

import pytest


def _store(tmp_path):
    from src.company_space.store import CompanySpaceStore
    store = CompanySpaceStore(str(tmp_path / "space.db"))
    company = store.create_company("Acme", "owner1")
    return store, company["space_id"]


def test_record_value_authority():
    from src.common.record_value import (
        record_id_or_none, record_kind_or_none, record_payload_or_none)

    assert record_kind_or_none(" space_task ") == "space_task"
    for bad in ("", "  ", None, ["chat"], 1, True, "chat\nrecord.deleted",
                "two words", "a\x00b", "k" * 65):
        assert record_kind_or_none(bad) is None, repr(bad)[:40]
    assert record_payload_or_none(None) == ""
    assert record_payload_or_none(' {"a": 1}\n') == ' {"a": 1}\n'
    for bad in (["x"], 123, b"x", "a\x00b", "a\ud800b", "a\u202eb",
                "x" * 100001):
        assert record_payload_or_none(bad) is None, repr(bad)[:40]
    assert record_id_or_none(" sp-abc ") == "sp-abc"
    assert record_id_or_none("") == ""
    for bad in (["x"], 1, "a b", "a\nb", "x" * 129):
        assert record_id_or_none(bad) is None, repr(bad)[:40]


def test_add_record_rejects_garbage(tmp_path):
    store, sid = _store(tmp_path)
    rid = store.add_record(sid, "chat", "hello")
    assert store.records(sid)[0]["record_id"] == rid
    for args in ((sid, "chat\nrecord.deleted", "x"),
                 (sid, ["chat"], "x"), (sid, "", "x"),
                 (sid, "k" * 100000, "x"), (sid, "chat", ["x"]),
                 (sid, "chat", "a\x00b"), (sid, "chat", "x" * 500000),
                 (sid, "chat", "x", ["bot"]), (["sid"], "chat", "x")):
        with pytest.raises((ValueError, LookupError)):
            store.add_record(*args)
    assert len(store.records(sid)) == 1
    actions = [r["action"] for r in store.audit(sid)]
    assert "record.chat\nrecord.deleted" not in actions
    assert actions.count("record.chat") == 1


def test_records_read_faces_bounded_and_clean(tmp_path):
    store, sid = _store(tmp_path)
    for i in range(5):
        store.add_record(sid, "chat", f"m{i}")
    assert len(store.records(sid, limit=2)) == 2
    assert len(store.records(sid, limit=-1)) >= 1
    assert store.records(sid, ["chat"]) == []
    assert store.records(["sid"]) == []
    assert store.records(sid, "chat\nx") == []
    # Stored bad rows must not crash the JSON read face.
    store._conn.execute(
        "INSERT INTO space_records VALUES(?,?,?,?,?,?)",
        ("bad1", sid, "chat", "", b"\xff\xfe blob", "junk"))
    store._conn.commit()
    recs = store.records(sid)
    json.dumps(recs)
    bad = [r for r in recs if r["record_id"] == "bad1"][0]
    assert bad["payload"] == "" and bad["created_at"] is None


def test_update_delete_judgement(tmp_path):
    store, sid = _store(tmp_path)
    rid = store.add_record(sid, "space_task", '{"done": false}')
    assert store.update_record_payload(rid, sid, '{"done": true}')
    assert store.records(sid)[0]["payload"] == '{"done": true}'
    with pytest.raises(ValueError):
        store.update_record_payload(rid, sid, ["x"])
    with pytest.raises(ValueError):
        store.update_record_payload(rid, sid, "a\x00b")
    assert store.update_record_payload(["r"], sid, "x") is False
    assert store.update_record_payload(rid, ["sid"], "x") is False
    assert store.delete_record(["r"], sid) is False
    assert store.delete_record(rid, sid) is True
    assert store.records(sid) == []
