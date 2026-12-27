"""org-export-check 20261227 guards: grant endpoint / gate truthiness /
per-doc isolation shapes fail-closed (export-check-b residual)."""
from __future__ import annotations

import io
import json
import zipfile
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import pytest
from fastapi import HTTPException
from pydantic import ValidationError

import src.gateway.org_export as oe


def _ctx(principal="alice", subtree=("alice", "bob")):
    return SimpleNamespace(
        subtree=tuple(subtree), principal=principal,
        is_root=True, standalone=False, viewed_as_by=None)


def _payload(**kw):
    base = dict(scope_type="knowledge_all", grantee="bob",
                document_id="", expires_in_days=None, note="")
    base.update(kw)
    return SimpleNamespace(**base)


def test_grant_endpoint_garbage_never_reaches_core():
    mgr = MagicMock()
    mgr.get_account.return_value = object()
    for payload in (
        _payload(grantee={"token": "S"}),
        _payload(grantee="bob\r\nx"),
        _payload(document_id={"token": "S"}),
        _payload(expires_in_days="false"),
        _payload(expires_in_days=True),
        _payload(note={"token": "S"}),
        _payload(scope_type={"x": 1}),
    ):
        with patch.object(oe, "get_identity_manager", return_value=mgr), \
                patch.object(oe, "create_grant") as cg:
            with pytest.raises(HTTPException):
                oe.create_export_grant(payload, _ctx())
            cg.assert_not_called()
            mgr.get_account.assert_not_called()
        mgr.reset_mock()
        mgr.get_account.return_value = object()


def test_grant_models_strict_types():
    with pytest.raises(ValidationError):
        oe.ExportGrantRequest(grantee="bob", expires_in_days=True)
    with pytest.raises(ValidationError):
        oe.ExportGrantRequest(grantee="bob", expires_in_days="30")
    with pytest.raises(ValidationError):
        oe.OrgExportRequest(confirm="yes")
    with pytest.raises(ValidationError):
        oe.OrgExportRequest(confirm=1)
    assert oe.OrgExportRequest(confirm=True).confirm is True


def test_revoke_and_list_judged_identity_and_truthiness():
    with patch.object(oe, "revoke_grant", return_value="false"):
        with pytest.raises(HTTPException):
            oe.revoke_export_grant("g1", _ctx())
    with patch.object(oe, "revoke_grant", return_value=True) as rg:
        with pytest.raises(HTTPException):
            oe.revoke_export_grant({"token": "S"}, _ctx())
        rg.assert_not_called()
        assert oe.revoke_export_grant(" g1 ", _ctx()) == {
            "ok": True, "revoked": "g1"}
    with patch.object(oe, "list_grants",
                      return_value={"granted": [{"token": "S", "id": 1}],
                                    "received": "x"}) as lg:
        out = oe.list_export_grants(_ctx(principal={"token": "S"}))
        lg.assert_called_once_with("")
        assert out == {"granted": [{"id": 1}], "received": []}


class _Svc:
    def list_documents(self, limit, offset, scope):
        if offset:
            return {"documents": [], "total": 0}
        return {"documents": [
            {"document_id": "alice:d1", "title": "T1", "space_id": "sp"},
            {"document_id": "alice:d2", "title": "T2", "space_id": "sp"},
        ], "total": 2}

    def document_chunks(self, doc, scope):
        if doc.endswith("d1"):
            raise RuntimeError("boom")
        return {"chunks": [{"text": "ok2"}]}


def _archive(member_ok):
    mgr = MagicMock()
    mgr.list_all_employees.return_value = [{
        "name": "e", "owner_account_id": "alice", "owner_explicit": True,
        "employee_id": "e1"}]
    mgr.list_goals.return_value = [{
        "goal_id": "g", "owner_account_id": "alice", "owner_explicit": True}]
    with patch.object(oe, "get_identity_manager", return_value=MagicMock()), \
            patch("src.gateway.ai_management.AIStateManager",
                  return_value=mgr), \
            patch("src.gateway.space_guard.entity_space_member_ok",
                  return_value=member_ok), \
            patch("src.gateway.space_guard.agent_space_member_ok",
                  return_value=member_ok), \
            patch("src.gateway.space_guard.agent_name_space_member_ok",
                  return_value=member_ok), \
            patch("src.gateway.space_guard.goal_space_member_ok",
                  return_value=member_ok):
        return oe.build_org_export_archive(
            _ctx(subtree=("alice",)), reason="r", accounts=["alice"],
            knowledge_service=_Svc())


def test_archive_space_gate_only_true_and_chunk_failure_isolated():
    _data, manifest = _archive("false")
    assert manifest["contents"]["alice"] == {
        "knowledge_documents": 0, "employees": 0, "goals": 0}
    data, manifest = _archive(True)
    assert manifest["contents"]["alice"]["knowledge_documents"] == 1
    docs = json.loads(zipfile.ZipFile(io.BytesIO(data)).read(
        "knowledge.json"))["documents"]
    assert [d["document_id"] for d in docs] == ["alice:d2"]


def test_claim_gates_only_true_and_assign_fake_success_rejected():
    mgr = MagicMock()
    mgr.list_goals.return_value = [{
        "goal_id": "g1", "owner_explicit": False,
        "assigned_employee_id": "e1"}]
    mgr.list_all_employees.return_value = []
    mgr.assign_goal_owner.return_value = "false"
    ident = MagicMock()
    ctx = _ctx(subtree=("alice",))
    with patch("src.gateway.ai_management.AIStateManager", return_value=mgr), \
            patch.object(oe, "get_identity_manager", return_value=ident), \
            patch.object(oe, "_item_space_id", return_value="sp1"), \
            patch("src.company_space.is_space_member", return_value="false"):
        with pytest.raises(HTTPException):
            oe.claim_unassigned_item(
                ctx, kind="goal", item_id="g1", owner="alice", surface="s")
        mgr.assign_goal_owner.assert_not_called()
    with patch("src.gateway.ai_management.AIStateManager", return_value=mgr), \
            patch.object(oe, "get_identity_manager", return_value=ident), \
            patch.object(oe, "_item_space_id", return_value="sp1"), \
            patch("src.company_space.is_space_member", return_value=True):
        with pytest.raises(HTTPException):
            oe.claim_unassigned_item(
                ctx, kind="goal", item_id="g1", owner="alice", surface="s")
    ident.record_event.assert_not_called()


def test_claim_root_gate_only_true_and_manager_failure_lenient():
    mgr = MagicMock()
    mgr.list_goals.side_effect = RuntimeError("x")
    mgr.list_all_employees.return_value = []
    ctx = _ctx(subtree=("alice",))
    with patch("src.gateway.space_guard.principal_is_root",
               return_value="false"):
        with pytest.raises(HTTPException):
            oe.list_export_claim_items(ctx)
    with patch("src.gateway.ai_management.AIStateManager", return_value=mgr), \
            patch("src.gateway.space_guard.principal_is_root",
                  return_value=True):
        out = oe.list_export_claim_items(ctx)
    assert out["counts"] == {"goals": 0, "employees": 0}
