"""Office doc-comments judgement sole authority is
the TS core (dual214 A): src/office/doc_comments.py
judges through
sidecar/src/office-doc-comments-judgement.ts via
the resident test transport injected in conftest;
only typed facts (probe outcomes, text lengths,
integer-gate facts) cross IPC -- space, doc,
author, body and quote text never do -- and a core
outage fails closed."""
from __future__ import annotations

import pytest

import src.dual_engine.office_doc_comments_judgement as contract
from src.office import OfficeError
from src.office.doc_comments import DocCommentStore


def test_add_get_list_resolve_delete_roundtrip(tmp_path):
    store = DocCommentStore(tmp_path / "c.db")
    made = store.add(
        " sp1 ", " doc1 ", " Ann ", " hello ",
        anchor={"page": 2, "start_offset": 3,
                "end_offset": 9, "quote": " hi ",
                "ignored": True})
    assert made["space_id"] == "sp1"
    assert made["doc_id"] == "doc1"
    assert made["author"] == "Ann"
    assert made["body"] == "hello"
    assert made["anchor"] == {
        "page": 2, "start_offset": 3, "end_offset": 9,
        "quote": "hi"}
    assert made["resolved"] is False
    reply = store.add(
        "sp1", "doc1", "Bob", "re", parent_id=made["id"])
    assert reply["parent_id"] == made["id"]
    assert store.get("sp2", made["id"]) is None
    assert [c["id"] for c in store.list("sp1", "doc1")] == [
        made["id"], reply["id"]]
    assert store.resolve("sp1", made["id"], " Ann ") is True
    assert store.resolve("sp1", "missing", "Ann") is False
    assert [c["id"] for c in store.list(
        "sp1", "doc1", include_resolved=False)] == [reply["id"]]
    assert store.delete("sp1", reply["id"]) is True
    assert store.delete("sp1", reply["id"]) is False


def test_shape_errors_keep_legacy_messages(tmp_path):
    store = DocCommentStore(tmp_path / "c.db")
    with pytest.raises(OfficeError, match="必须带 space_id"):
        store.add(" ", "d", "a", "b")
    with pytest.raises(OfficeError, match="doc_id 不能为空"):
        store.add("sp1", " ", "a", "b")
    with pytest.raises(OfficeError, match=r"author 过长（上限 100）"):
        store.add("sp1", "d", "x" * 101, "b")
    with pytest.raises(OfficeError, match="anchor 必须是对象"):
        store.add("sp1", "d", "a", "b", anchor=[1])
    with pytest.raises(OfficeError, match=r"anchor\.page 必须是"):
        store.add("sp1", "d", "a", "b", anchor={"page": True})
    with pytest.raises(
            OfficeError, match=r"anchor\.start_offset 必须是非负整数"):
        store.add(
            "sp1", "d", "a", "b", anchor={"start_offset": -1})
    with pytest.raises(
            OfficeError,
            match="anchor.end_offset 不能小于 start_offset"):
        store.add(
            "sp1", "d", "a", "b",
            anchor={"start_offset": 5, "end_offset": 4})
    with pytest.raises(
            OfficeError, match=r"anchor\.quote 过长（上限 500）"):
        store.add(
            "sp1", "d", "a", "b", anchor={"quote": "x" * 501})
    with pytest.raises(OfficeError, match="父评论不存在"):
        store.add("sp1", "d", "a", "b", parent_id="nope")
    with pytest.raises(OfficeError, match="resolved_by 不能为空"):
        store.resolve("sp1", "x", " ")


def test_core_unavailable_fails_closed(tmp_path, monkeypatch):
    store = DocCommentStore(tmp_path / "c.db")

    def _down():
        raise contract.SidecarUnavailableError("down")

    monkeypatch.setattr(contract, "default_client", _down)
    with pytest.raises(contract.SidecarUnavailableError):
        store.add("sp1", "d", "a", "b")
