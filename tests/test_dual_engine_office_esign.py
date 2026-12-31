"""Office esign judgement TS sole authority (dual312 A)."""
from __future__ import annotations

import pytest

import src.dual_engine.office_esign_judgement as contract
from src.office import OfficeError
from src.office.esign import ESignStore


def _store(tmp_path):
    store = ESignStore(tmp_path / "e.db")
    req = store.create("s1", "合同", document_bytes=b"doc",
                       signer_name="张三", signer_contact="a@b.c",
                       created_by="alice")
    return store, req


def test_full_flow_and_honest_flags(tmp_path):
    store, req = _store(tmp_path)
    assert req["status"] == "draft"
    assert req["sent_externally"] is False
    assert req["legally_signed"] is False
    store.request_approval("s1", req["id"], requested_by="bob")
    store.record_approval("s1", req["id"], approver="carol",
                          approval_ref="ref1")
    store.record_external_send("s1", req["id"], actor="bob")
    done = store.record_signature("s1", req["id"],
                                  signer_name="张三",
                                  evidence_ref="ev1")
    assert done["status"] == "signature_recorded"
    assert store.get("s2", req["id"]) is None


def test_gates_refuse_in_legacy_order(tmp_path):
    store, req = _store(tmp_path)
    with pytest.raises(OfficeError, match="space_id"):
        store.create("", "t", document_bytes=b"x",
                     signer_name="a", signer_contact="b",
                     created_by="c")
    with pytest.raises(OfficeError, match="document_sha256"):
        store.create("s1", "", document_sha256="bad",
                     signer_name="a", signer_contact="b",
                     created_by="c")
    with pytest.raises(OfficeError, match="不能执行"):
        store.record_approval("s1", req["id"], approver="carol",
                              approval_ref="r")
    store.request_approval("s1", req["id"], requested_by="bob")
    with pytest.raises(OfficeError, match="不自批"):
        store.record_approval("s1", req["id"], approver="alice",
                              approval_ref="r")
    with pytest.raises(OfficeError, match="不自批"):
        store.record_approval("s1", req["id"], approver="bob",
                              approval_ref="r")


def test_core_unavailable_fails_closed(tmp_path, monkeypatch):
    def boom():
        raise RuntimeError("down")
    monkeypatch.setattr(contract, "default_client", boom)
    store = ESignStore(tmp_path / "e.db")
    with pytest.raises(RuntimeError):
        store.list("s1")
