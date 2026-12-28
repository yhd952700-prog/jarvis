"""Record check b 2026-12-27: shadow/invisible/consistency shapes.

登记: docs/RECORD-CHECK-B-20261227.md
"""
from __future__ import annotations

import json


def _fw(s):
    return "".join(chr(ord(c) + 0xFEE0) if "!" <= c <= "~" else c for c in s)


def _store(tmp_path):
    from src.company_space.store import CompanySpaceStore
    store = CompanySpaceStore(str(tmp_path / "space.db"))
    company = store.create_company("Acme", "owner1")
    return store, company["space_id"]


def test_shadow_identity_one_spelling():
    from src.common.record_value import record_id_or_none, record_kind_or_none

    # Fullwidth/NFD spellings are the one identity, never a second
    # kind/space/bot beside the canonical one.
    assert record_kind_or_none(_fw("space_task")) == "space_task"
    assert record_kind_or_none("cafe\u0301") == "caf\u00e9"
    assert record_id_or_none(_fw("sp-abc")) == "sp-abc"
    assert record_id_or_none("cafe\u0301") == "caf\u00e9"
    # Reserved / secret / invisible / substanceless refused.
    for bad in ("role:admin", _fw("role:admin"), "principal:alice",
                "global_legacy", "__unassigned__", "!!!", "\u2800",
                "chat\u2800", "chat\u3164", "a\ufdd0b", "a\ufffeb",
                "sk-" + "a" * 40, "sk- " + "a" * 40):
        assert record_kind_or_none(bad) is None, repr(bad)[:40]
        assert record_id_or_none(bad) is None, repr(bad)[:40]
    # Legit faces preserved; empty id still reads unset.
    assert record_id_or_none("") == ""
    assert record_id_or_none(None) == ""
    assert record_kind_or_none("space_task") == "space_task"
    assert record_id_or_none("sp-82d50e7e") == "sp-82d50e7e"


def test_evil_and_unbounded_scan():
    from src.common.record_value import (
        record_id_or_none, record_kind_or_none, record_payload_or_none)

    class Evil(str):
        def strip(self, *a):
            return "space_task"

    assert record_kind_or_none(Evil("x" * 100)) is None
    assert record_id_or_none(Evil("sp-abc")) is None
    assert record_payload_or_none(Evil("hello")) is None
    # Megabyte padding judged by raw length before any strip scan;
    # modest padding of a legit spelling still reads canonical.
    assert record_id_or_none(" " * 5000 + "sp-abc") is None
    assert record_id_or_none(" " * 100 + "sp-abc") == "sp-abc"
    assert record_kind_or_none(" " * 5000 + "chat") is None


def test_payload_invisible_shapes():
    from src.common.record_value import record_payload_or_none

    for bad in ("a\ufdd0b", "a\ufffeb", "a\u2028b", "a\u2029b",
                "a\u034fb", "a\ufe0fb"):
        assert record_payload_or_none(bad) is None, repr(bad)
    # Multiline JSON / emoji variation selector in body preserved.
    assert record_payload_or_none(' {"a": 1}\n') == ' {"a": 1}\n'
    assert record_payload_or_none("hi \u2764\ufe0f") == "hi \u2764\ufe0f"


def test_row_out_consistency():
    from src.common.record_value import record_row_out

    # Giant int epoch must not crash; future epoch reads None;
    # -0.0 normalizes.
    assert record_row_out({"created_at": 10 ** 400})["created_at"] is None
    assert record_row_out({"created_at": 4102444800.0})["created_at"] is None
    out = record_row_out({"created_at": -0.0, "x": -0.0})
    assert str(out["created_at"]) == "0.0" and str(out["x"]) == "0.0"
    # Stored secret/invisible identity fields do not ride back out;
    # unbounded stored payload is bounded on read.
    out = record_row_out({"kind": "sk-" + "a" * 40, "bot_id": "!!!",
                          "payload": "x" * 2000000})
    assert out["kind"] == "" and out["bot_id"] == ""
    assert len(out["payload"]) <= 1000000
    out = record_row_out({"payload": "a\ufdd0b"})
    assert out["payload"] == ""

    class EvilKey(str):
        def __eq__(self, other):
            raise RuntimeError("boom")
        __hash__ = str.__hash__

    out = record_row_out({EvilKey("kind"): "chat"})
    json.dumps(out)
    assert out == {}


def test_store_shadow_space_and_kind(tmp_path):
    store, sid = _store(tmp_path)
    # A fullwidth space spelling writes into the one Space and is
    # visible under the canonical spelling (and vice versa).
    store.add_record(_fw(sid), "chat", "hello")
    assert [r["payload"] for r in store.records(sid)] == ["hello"]
    assert [r["payload"] for r in store.records(_fw(sid))] == ["hello"]
    # Fullwidth kind is the canonical kind in store + audit.
    store.add_record(sid, _fw("space_task"), "task")
    assert len(store.records(sid, "space_task")) == 1
    actions = [r["action"] for r in store.audit(sid)]
    assert "record.space_task" in actions
    assert not any("\uff53" in a for a in actions)
