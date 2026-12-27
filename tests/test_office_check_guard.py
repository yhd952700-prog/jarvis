"""office-check guard: esign/doc-comment shapes fail-closed.

Fake judges mirror the TS cores' verdicts from staged facts;
tamper variants prove caller-side verdict reconciliation.
Real TS flow stays covered by dual-engine office tests.
"""
from __future__ import annotations

import sqlite3

import pytest

import src.dual_engine.office_doc_comments_judgement as doc_contract
import src.dual_engine.office_esign_judgement as esign_contract
from src.office import OfficeError, require_space, require_text
from src.office.doc_comments import DocCommentStore
from src.office.esign import ESignStore

TRANSITIONS = {
    "request_approval": ("draft", "pending_approval"),
    "record_approval": ("pending_approval", "approved"),
    "record_external_send": ("approved", "send_recorded"),
    "record_signature": ("send_recorded", "signature_recorded"),
}
TEXT_LIMITS = {"doc_id": 200, "author": 100, "body": 4000,
               "anchor.quote": 500, "resolved_by": 100}


def fake_esign(method, envelope, facts):
    if facts.get("outcome") == "error":
        return {"action": "raise", "source": facts["error_stage"]}
    phase = facts["phase"]
    if phase == "space":
        return {"action": "refuse_space" if facts["empty"] else "proceed"}
    if phase == "text":
        if facts["empty"]:
            return {"action": "refuse_text_empty"}
        if facts["too_long"]:
            return {"action": "refuse_text_long", "limit": facts["limit"]}
        return {"action": "proceed", "limit": facts["limit"]}
    if phase == "sha":
        ok = facts["has_bytes"] or facts["sha_valid"]
        return {"action": "proceed" if ok else "refuse_sha"}
    if phase == "transition":
        expect, target = TRANSITIONS[facts["transition"]]
        if not facts["exists"]:
            return {"action": "refuse_missing"}
        if facts["status"] != expect:
            return {"action": "refuse_status", "expect": expect}
        return {"action": "proceed", "expect": expect, "target": target}
    if phase == "approve":
        if not facts["exists"]:
            return {"action": "refuse_missing"}
        if facts["is_creator"] or facts["is_requester"]:
            return {"action": "refuse_self_approve"}
        return {"action": "proceed"}
    if phase == "signer":
        if not facts["exists"]:
            return {"action": "refuse_missing"}
        return {"action": "proceed" if facts["matches"]
                else "refuse_signer"}
    raise AssertionError(phase)


def fake_doc(method, envelope, params):
    if params.get("error_source"):
        return {"action": "raise", "source": params["error_source"]}
    phase = params["phase"]
    if phase == "space":
        return {"action": "proceed" if params["space_kind"] == "ok"
                else "refuse_space"}
    if phase == "text":
        if params["empty"]:
            return {"action": "refuse_text_empty"}
        limit = TEXT_LIMITS[params["field"]]
        if params["length"] > limit:
            return {"action": "refuse_text_long", "limit": limit}
        return {"action": "proceed"}
    if phase == "anchor_kind":
        if params["is_none"]:
            return {"action": "anchor_empty"}
        return {"action": "proceed" if params["is_dict"]
                else "refuse_anchor_object"}
    if phase in ("anchor_page", "anchor_offset"):
        refuse = "refuse_page" if phase == "anchor_page" else "refuse_offset"
        below = params.get("below_min", params.get("below_zero"))
        if not params["present"]:
            return {"action": "proceed"}
        if not params["is_int"] or params["is_bool"] or below:
            return {"action": refuse}
        return {"action": "proceed"}
    if phase == "anchor_offsets_fetch":
        return {"action": "proceed"}
    if phase == "anchor_order":
        bad = params["both_present"] and params["lt"]
        return {"action": "refuse_offset_order" if bad else "proceed"}
    if phase == "anchor_quote_fetch":
        return {"action": "quote_present" if params["present"]
                else "quote_absent"}
    if phase == "parent":
        return {"action": "check_parent" if params["truthy"]
                else "skip_parent"}
    if phase == "parent_row":
        return {"action": "proceed" if params["found"]
                else "refuse_parent_missing"}
    if phase == "include_resolved":
        return {"action": "include_all" if params["truthy"]
                else "only_open"}
    if phase == "list_doc":
        return {"action": "proceed"}
    if phase == "row_present":
        return {"action": "found" if params["present"] else "missing"}
    if phase == "rowcount":
        return {"action": "changed" if params["count"] else "unchanged"}
    raise AssertionError(phase)


@pytest.fixture(autouse=True)
def _fake_judges(monkeypatch):
    monkeypatch.setattr(esign_contract, "judge", fake_esign)
    monkeypatch.setattr(doc_contract, "judge", fake_doc)


def _esign(tmp_path):
    store = ESignStore(tmp_path / "e.db")
    req = store.create("s1", "合同", document_bytes=b"doc",
                       signer_name="Bob", signer_contact="b@x",
                       created_by="alice")
    return store, req


def test_require_helpers_exact_text():
    for bad in ({"api_key": "SECRET"}, ["s1"], 123, True):
        with pytest.raises(OfficeError):
            require_space(bad)
        with pytest.raises(OfficeError):
            require_text(bad, "title")
    class Evil(str):
        def __str__(self):
            raise RuntimeError("SECRET hook")
    with pytest.raises(OfficeError):
        require_space(Evil("s1"))
    assert require_space(" s1 ") == "s1"
    assert require_text(" hi ", "title") == "hi"


def test_esign_container_shapes_refused(tmp_path):
    store, req = _esign(tmp_path)
    secret = {"api_key": "SECRET"}
    for kwargs in (
            dict(title=secret), dict(signer_name=secret),
            dict(created_by=secret)):
        call = dict(space_id="s1", title="T", document_sha256="a" * 64,
                    signer_name="Bob", signer_contact="b@x",
                    created_by="alice")
        call.update(kwargs)
        with pytest.raises(OfficeError) as exc:
            store.create(**call)
        assert "SECRET" not in str(exc.value)
    with pytest.raises(OfficeError):
        store.create(secret, "T", document_sha256="a" * 64,
                     signer_name="Bob", signer_contact="b@x",
                     created_by="alice")
    # int document_bytes must not hash zero bytes into a digest
    with pytest.raises(OfficeError):
        store.create("s1", "T", document_bytes=5, signer_name="Bob",
                     signer_contact="b@x", created_by="alice")
    with pytest.raises(OfficeError):
        store.create("s1", "T", document_bytes="doc", signer_name="Bob",
                     signer_contact="b@x", created_by="alice")
    assert store.get("s1", secret) is None
    assert len(store.list("s1")) == 1
    assert req["status"] == "draft"


def test_esign_verdict_tamper_refused(tmp_path, monkeypatch):
    store, req = _esign(tmp_path)

    def tamper_target(method, envelope, facts):
        verdict = fake_esign(method, envelope, facts)
        if facts.get("phase") == "transition":
            return {"action": "proceed", "expect": "draft",
                    "target": "signature_recorded"}
        return verdict
    monkeypatch.setattr(esign_contract, "judge", tamper_target)
    with pytest.raises((OfficeError, TypeError)):
        store.request_approval("s1", req["id"], requested_by="bob")
    monkeypatch.setattr(esign_contract, "judge", fake_esign)
    assert store.get("s1", req["id"])["status"] == "draft"

    store.request_approval("s1", req["id"], requested_by="bob")

    def bogus_approve(method, envelope, facts):
        if facts.get("phase") == "approve":
            return {"action": "whatever", "api_key": "SECRET"}
        return fake_esign(method, envelope, facts)
    monkeypatch.setattr(esign_contract, "judge", bogus_approve)
    with pytest.raises((OfficeError, TypeError)):
        store.record_approval("s1", req["id"], approver="alice",
                              approval_ref="ref")
    monkeypatch.setattr(esign_contract, "judge", fake_esign)
    assert store.get("s1", req["id"])["status"] == "pending_approval"


def test_esign_tampered_row_invisible(tmp_path):
    store, req = _esign(tmp_path)
    conn = sqlite3.connect(tmp_path / "e.db")
    # approved with no approver/ref: incoherent stock row
    conn.execute(
        "INSERT INTO esign_requests VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
        ("tamper1", "s1", "T", "c" * 64, "Bob", "b@x", "alice", "bob",
         "", "", "", "approved", "2026-01-01", "2026-01-01"))
    conn.execute(
        "INSERT INTO esign_requests VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
        ("tamper2", "s1", "T", "not-a-sha", "Bob", "b@x", "alice", "",
         "", "", "", "draft", "2026-01-01", "2026-01-01"))
    conn.commit()
    conn.close()
    assert store.get("s1", "tamper1") is None
    assert store.get("s1", "tamper2") is None
    assert [r["id"] for r in store.list("s1")] == [req["id"]]
    with pytest.raises(OfficeError):
        store.record_external_send("s1", "tamper1", actor="alice")


def test_doc_container_and_flag_shapes(tmp_path):
    store = DocCommentStore(tmp_path / "c.db")
    secret = {"api_key": "SECRET"}
    with pytest.raises(OfficeError) as exc:
        store.add("s1", "doc1", secret, "hello")
    assert "SECRET" not in str(exc.value)
    with pytest.raises(OfficeError):
        store.add("s1", "doc1", "alice", "x",
                  anchor={"quote": secret})
    with pytest.raises(OfficeError):
        store.add("s1", "doc1", "alice", "x", anchor={"page": 10 ** 9})
    with pytest.raises(OfficeError):
        store.add("s1", "doc1", "alice", "x", parent_id=secret)
    made = store.add("s1", "doc1", "alice", "hello",
                     anchor={"page": 2, "quote": "原文"})
    assert store.resolve("s1", made["id"], "alice") is True
    # false-string must not include resolved rows
    assert store.list("s1", "doc1", include_resolved="false") == []
    assert len(store.list("s1", "doc1", include_resolved=True)) == 1
    assert store.get("s1", secret) is None
    assert store.delete("s1", secret) is False
    assert store.list("s1", secret) == []


def test_doc_verdict_tamper_and_bad_rows(tmp_path, monkeypatch):
    store = DocCommentStore(tmp_path / "c.db")
    made = store.add("s1", "doc1", "alice", "hello")

    def tamper(method, envelope, params):
        if params.get("phase") == "rowcount":
            return {"action": "changed", "api_key": "SECRET"}
        return fake_doc(method, envelope, params)
    monkeypatch.setattr(doc_contract, "judge", tamper)
    with pytest.raises((OfficeError, TypeError)):
        store.resolve("s1", "nope", "alice")
    with pytest.raises((OfficeError, TypeError)):
        store.delete("s1", made["id"])
    monkeypatch.setattr(doc_contract, "judge", fake_doc)
    # rolled back: row still present and unresolved
    row = store.get("s1", made["id"])
    assert row is not None and row["resolved"] is False

    conn = sqlite3.connect(tmp_path / "c.db")
    conn.execute(
        "INSERT INTO doc_comments VALUES (?,?,?,?,?,?,?,?,?,?)",
        ("tamper1", "s1", "doc1", None, "alice", "body",
         '{"api_key":"SECRET","page":"x"}', "false", "",
         "2026-01-01"))
    conn.execute(
        "INSERT INTO doc_comments VALUES (?,?,?,?,?,?,?,?,?,?)",
        ("tamper2", "s1", "doc1", None, "alice", "body",
         "not-json", 0, "", "2026-01-01"))
    conn.commit()
    conn.close()
    assert store.get("s1", "tamper1") is None
    assert store.get("s1", "tamper2") is None
    # one bad row must not kill the whole list
    assert [c["id"] for c in store.list("s1", "doc1")] == [made["id"]]



def test_transition_mirror_parity_with_ts_core():
    import pathlib
    import re

    from src.common.office_value import ESIGN_TRANSITIONS

    ts = pathlib.Path(
        "sidecar/src/office-esign-judgement.ts").read_text()
    found = {k: (a, b) for k, a, b in
             re.findall(r'(\w+): \["(\w+)", "(\w+)"\]', ts)}
    assert found == ESIGN_TRANSITIONS
