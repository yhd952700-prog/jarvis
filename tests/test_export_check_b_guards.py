"""export-check-b 20261226 guards: org export / claim shapes fail-closed."""
from __future__ import annotations

import io
import json
import zipfile
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import pytest
from fastapi import HTTPException

import src.gateway.org_export as oe


def _ctx(subtree, principal="root"):
    return SimpleNamespace(
        subtree=tuple(subtree), principal=principal,
        is_root=True, standalone=False, viewed_as_by=None,
    )


class _Svc:
    def __init__(self, pages=None, chunks=None):
        self.pages = pages or {}
        self.chunks = chunks

    def list_documents(self, limit, offset, scope):
        if offset:
            return {"documents": [], "total": 0}
        return self.pages.get(
            scope.principal, {"documents": [], "total": 0})

    def document_chunks(self, doc, scope):
        return self.chunks or {"chunks": [{"text": "hello"}]}


def _build(ctx, svc=None, mgr=None, **kw):
    mgr = mgr or MagicMock()
    if not isinstance(mgr.list_all_employees.return_value, list):
        mgr.list_all_employees.return_value = []
    if not isinstance(mgr.list_goals.return_value, list):
        mgr.list_goals.return_value = []
    ident = MagicMock()
    with patch.object(oe, "get_identity_manager", return_value=ident), \
            patch("src.gateway.ai_management.AIStateManager",
                  return_value=mgr), \
            patch("src.gateway.space_guard.entity_space_member_ok",
                  return_value=True), \
            patch("src.gateway.space_guard.agent_space_member_ok",
                  return_value=True), \
            patch("src.gateway.space_guard.agent_name_space_member_ok",
                  return_value=True), \
            patch("src.gateway.space_guard.goal_space_member_ok",
                  return_value=True):
        data, manifest = oe.build_org_export_archive(
            ctx, knowledge_service=svc or _Svc(), **kw)
    return data, manifest, ident


def test_accounts_bare_string_is_one_and_duplicates_deduped():
    svc = _Svc({"alice": {"documents": [
        {"document_id": "alice:d1", "title": "T"}], "total": 1}})
    data, manifest, _ = _build(
        _ctx(["a", "l", "i", "c", "e", "alice"]), svc,
        reason="r", accounts="alice")
    assert manifest["authorization_source"]["scope_accounts"] == ["alice"]
    data, manifest, _ = _build(
        _ctx(["alice"]), svc, reason="r", accounts=["alice", "alice"])
    assert manifest["authorization_source"]["scope_accounts"] == ["alice"]
    docs = json.loads(zipfile.ZipFile(io.BytesIO(data)).read(
        "knowledge.json"))["documents"]
    assert len(docs) == 1


def test_container_principal_reason_never_repr_and_crlf_reason_clean():
    data, manifest, ident = _build(
        _ctx(["alice"], principal={"token": "SECRET"}),
        reason={"token": "SECRET2"}, accounts=["alice"])
    blob = zipfile.ZipFile(io.BytesIO(data)).read("README.md")
    assert b"SECRET" not in blob
    assert manifest["operator"] == ""
    assert manifest["authorization_source"]["reason"] == ""
    assert "SECRET" not in repr(ident.record_event.call_args)
    data, manifest, _ = _build(
        _ctx(["alice"]), reason="x\n- forged", accounts=["alice"])
    readme = zipfile.ZipFile(io.BytesIO(data)).read("README.md").decode()
    assert "\n- forged" not in readme
    assert "\n" not in manifest["authorization_source"]["reason"]


def test_container_subtree_and_accounts_never_repr_identity():
    with pytest.raises(HTTPException):
        _build(_ctx([{"token": "S"}]), reason="r",
               accounts=[{"token": "S"}])
    with pytest.raises(HTTPException):
        _build(_ctx(["alice"]), reason="r", accounts=[{"token": "S"}])


def test_safe_name_collision_never_duplicate_zip_entries():
    data, manifest, _ = _build(
        _ctx(["a/b", "a-b"]), reason="r", accounts=["a/b", "a-b"])
    names = zipfile.ZipFile(io.BytesIO(data)).namelist()
    assert len(names) == len(set(names))
    assert set(manifest["contents"]) == {"a/b", "a-b"}


def test_garbage_rows_skip_not_kill_valid_rows():
    mgr = MagicMock()
    mgr.list_all_employees.return_value = [
        {"owner_account_id": "alice", "owner_explicit": True,
         "name": "e1", "api_key": "SECRET3"},
        "garbage",
        {"owner_account_id": {"x": 1}, "owner_explicit": True,
         "name": "e2"},
    ]
    mgr.list_goals.return_value = [
        {"owner_account_id": "alice", "owner_explicit": True,
         "goal_id": "g1"},
        "garbage",
    ]
    svc = _Svc(
        {"alice": {"documents": [
            {"document_id": "alice:d1", "title": {"token": "S"}},
            "garbage",
            {"document_id": {"x": 1}, "title": "bad"},
        ], "total": "banana"}},
        chunks={"chunks": [{"text": "hi"}, "garbage",
                           {"text": {"token": "S2"}}]})
    data, manifest, _ = _build(
        _ctx(["alice"]), svc, mgr, reason="r", accounts=["alice"])
    assert manifest["contents"]["alice"] == {
        "knowledge_documents": 1, "employees": 1, "goals": 1}
    z = zipfile.ZipFile(io.BytesIO(data))
    assert b"SECRET3" not in z.read("accounts/alice/employees.json")
    assert b"SECRET" not in z.read("knowledge.json")


def test_claim_items_garbage_rows_and_container_fields():
    mgr = MagicMock()
    mgr.list_goals.return_value = [
        {"goal_id": {"token": "S"}, "state": ["x"],
         "created_at": None, "owner_explicit": False},
        "garbage",
        {"goal_id": "g1", "state": "open",
         "created_at": "2026-01-01", "owner_explicit": False},
    ]
    mgr.list_all_employees.return_value = [
        {"name": {"token": "S2"}, "display_name": ["d"],
         "employee_id": 123, "owner_explicit": False},
        {"name": "e1", "display_name": "E One",
         "employee_id": "emp1", "owner_explicit": False},
    ]
    with patch("src.gateway.space_guard.principal_is_root",
               return_value=True), \
            patch("src.gateway.ai_management.AIStateManager",
                  return_value=mgr):
        out = oe.list_export_claim_items(_ctx(["alice"]))
    assert "SECRET" not in repr(out) and "token" not in repr(out)
    assert [g["goal_id"] for g in out["goals"]] == ["g1"]
    assert [e["name"] for e in out["employees"]] == ["e1"]
    assert out["total"] == 2


def test_claim_container_identity_never_matches_repr():
    mgr = MagicMock()
    mgr.list_goals.return_value = [
        {"goal_id": "{'x': 1}", "owner_explicit": False}]
    mgr.list_all_employees.return_value = []
    with patch("src.gateway.ai_management.AIStateManager",
               return_value=mgr):
        with pytest.raises(HTTPException):
            oe.claim_unassigned_item(
                _ctx(["alice"]), kind="goal", item_id={"x": 1},
                owner="alice", surface="s")
        with pytest.raises(HTTPException):
            oe.claim_unassigned_item(
                _ctx(["alice"]), kind={"x": 1}, item_id="g",
                owner={"y": 2}, surface="s")
