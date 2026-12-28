"""crdt-check: materialized Doc fields judged, poisoned docs never crash/save."""
from __future__ import annotations

import base64

import pytest
from pycrdt import Doc, Map

from src.sync.engine import (build_bundle, make_entity, merge_bundle,
                             merge_docs, reconcile_doc)

SECRET = "sk-FAKEFAKEFAKEFAKEFAKE1234"


def doc_b64(fields, client_id=12345):
    doc = Doc(client_id=client_id)
    fields_map = doc.get("entity", type=Map)
    with doc.transaction():
        for key, value in fields.items():
            fields_map[key] = value
    return base64.b64encode(doc.get_update()).decode()


class Adapter:
    def __init__(self, local_doc=None):
        self._local_doc = local_doc
        self.saved = {}
        self.puts = []

    def client_id(self):
        return 4242

    def local_doc(self, kind, entity_id):
        return self._local_doc

    def save_doc(self, kind, entity_id, doc_b64):
        self.saved[(kind, entity_id)] = doc_b64

    def get(self, kind, entity_id):
        return None

    def put(self, kind, entity):
        self.puts.append(entity)

    def delete(self, kind, entity_id):
        pass

    def tombstone_at(self, kind, entity_id):
        return None

    def record_tombstone(self, kind, entity_id, stamp):
        pass


def bundle_with(crdt, payload=None):
    entity = make_entity("workbench_bots", "b1", "2026-01-01T00:00:00Z",
                         payload or {"name": "remote"}, crdt=crdt)
    return build_bundle("node2", "owner1", [entity])


def test_invalid_materialized_fields_reject_entity_not_crash_or_save():
    nested = Doc(client_id=999)
    root = nested.get("entity", type=Map)
    with nested.transaction():
        sub = Map()
        root["x"] = sub
        sub["y"] = "1"
    bad_docs = [
        doc_b64({"x": '{"v": NaN}'}),
        doc_b64({"x": '{"a": 1, "a": 2}'}),
        doc_b64({"x": "not json"}),
        doc_b64({"k" * 5000: '"v"'}),
        base64.b64encode(nested.get_update()).decode(),
    ]
    for bad in bad_docs:
        adapter = Adapter()
        report = merge_bundle(bundle_with(bad), adapter,
                              conflict_logger=lambda c: None,
                              expected_owner="owner1")
        assert report["kept"] == 1 and report["applied"] == 0
        assert adapter.saved == {} and adapter.puts == []


def test_deleted_marker_exact_and_payload_field_preserved():
    _b, payload, deleted, _c = merge_docs(
        None, doc_b64({"__deleted__": "0", "name": '"alive"'}))
    assert deleted is False and payload["name"] == "alive"
    doc, payload, deleted = reconcile_doc(
        None, {"__deleted__": "mine", "name": "x"}, client_id=111)
    assert deleted is False
    assert payload == {"__deleted__": "mine", "name": "x"}
    _b, payload2, deleted2, _c = merge_docs(None, doc)
    assert deleted2 is False and payload2["__deleted__"] == "mine"
    _b, _p, deleted3 = reconcile_doc(None, {"name": "x"}, deleted=True,
                                     client_id=111)
    assert deleted3 is True


def test_secret_fields_scrubbed_and_purged_from_saved_doc():
    adapter = Adapter()
    crdt = doc_b64({"name": '"remote"', "api_key": f'"{SECRET}"'})
    report = merge_bundle(bundle_with(crdt), adapter,
                          conflict_logger=lambda c: None,
                          expected_owner="owner1")
    assert report["applied"] == 1
    assert adapter.puts[0]["payload"] == {"name": "remote"}
    saved = adapter.saved[("workbench_bots", "b1")]
    _b, payload, _d, _c = merge_docs(None, saved)
    assert payload == {"name": "remote"}
    assert SECRET not in base64.b64decode(saved).decode("latin1")


def test_poisoned_local_doc_kept_not_crash():
    poisoned = base64.b64encode(b"not a yrs update at all........").decode()
    adapter = Adapter(local_doc=poisoned)
    report = merge_bundle(bundle_with(doc_b64({"name": '"remote"'})),
                          adapter, conflict_logger=lambda c: None,
                          expected_owner="owner1")
    assert report["kept"] == 1 and adapter.saved == {}


def test_client_id_and_deleted_flag_judged():
    for bad in [True, -1, 0, 10 ** 30, "123"]:
        with pytest.raises(ValueError):
            reconcile_doc(None, {"a": 1}, client_id=bad)
    with pytest.raises(ValueError):
        reconcile_doc(None, {"a": 1}, deleted="false", client_id=111)
    with pytest.raises(ValueError):
        merge_docs(None, doc_b64({"a": "1"}), client_id=-1)


def test_field_count_bounded():
    many = {f"f{i}": '"v"' for i in range(10001)}
    with pytest.raises(ValueError):
        merge_docs(None, doc_b64(many))
