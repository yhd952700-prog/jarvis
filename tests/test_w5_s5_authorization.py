"""Wave 5 §5 授权：共享知识库授权、组织级导出、manifest、待归属区。

服务端执行所有权/授权：无授权的他人文档不进个人导出；授权过期/撤销
后新导出不再包含；组织导出须专门权限+确认+理由；无归属内容只进
待归属区由根人工认领。
"""
from __future__ import annotations

import pytest

from src.gateway.account_context import AccountContext
from src.kernels.identity._accounts import AccountNode


def _ctx(principal, subtree, root, permissions=frozenset()):
    node = AccountNode(
        principal=principal,
        parent_id=None if root else "root1",
        depth=0 if root else 1,
        root_id=principal if root else "root1",
        permissions=permissions,
    )
    return AccountContext(
        principal=principal, node=node, subtree=tuple(subtree), standalone=False
    )


class _FakeKnowledge:
    """按 scope.owners 过滤的假知识库（模拟真实 store 的归属过滤）。"""

    def __init__(self):
        self.docs = {
            "root1--root-doc": {"owner": "root1", "title": "Root Doc",
                                "source": "manual", "text": "ROOT-TEXT"},
            "member1--member-doc": {"owner": "member1", "title": "Member Doc",
                                    "source": "upload", "text": "MEMBER-TEXT"},
            "member1--member-doc2": {"owner": "member1", "title": "Member Doc 2",
                                     "source": "upload", "text": "MEMBER-TEXT-2"},
        }

    def list_documents(self, limit=200, offset=0, scope=None):
        owners = scope.owners if scope is not None else None
        rows = [
            {"document_id": doc_id, "title": d["title"], "source": d["source"]}
            for doc_id, d in self.docs.items()
            if owners is None or d["owner"] in owners
        ]
        return {"documents": rows[offset:offset + limit], "total": len(rows)}

    def document_chunks(self, document_id, scope=None):
        doc = self.docs.get(document_id)
        if doc is None:
            return {"chunks": []}
        if scope is not None and scope.owners is not None \
                and doc["owner"] not in scope.owners:
            return {"chunks": []}
        return {"chunks": [{"text": doc["text"]}]}


@pytest.fixture()
def grant_db(tmp_path, monkeypatch):
    monkeypatch.setenv("JARVIS_EXPORT_AUTH_DB", str(tmp_path / "grants.sqlite3"))
    return tmp_path


def test_shared_knowledge_requires_owner_grant(grant_db):
    from src.gateway.data_portability import export_knowledge
    from src.gateway.export_authorization import create_grant, revoke_grant

    service = _FakeKnowledge()
    root_ctx = _ctx("root1", ("root1", "member1"), True)

    # 无授权：根个人导出只有自己的文档，他人文档不进包。
    docs, manifest = export_knowledge(root_ctx, service=service)
    assert [d["document_id"] for d in docs] == ["root-doc"]
    assert manifest["shared_documents"] == 0
    assert manifest["authorization_sources"] == []

    # 原所有者授予单篇：导出含该篇，保留所有者/来源/授权记录。
    grant = create_grant(
        owner="member1", grantee="root1",
        scope_type="knowledge_document", document_id="member-doc",
    )
    docs, manifest = export_knowledge(root_ctx, service=service)
    shared = [d for d in docs if d["owner_account_id"] == "member1"]
    assert [d["document_id"] for d in shared] == ["member-doc"]
    assert shared[0]["source"] == "upload"
    assert shared[0]["authorization"]["grant_id"] == grant["grant_id"]
    assert shared[0]["authorization"]["granted_by"] == "member1"
    assert manifest["shared_documents"] == 1
    assert manifest["authorization_sources"][0]["owner"] == "member1"
    assert manifest["authorization_sources"][0]["documents_exported"] == 1

    # 撤销后：新导出不再包含（已下载的包无法召回，不作承诺）。
    assert revoke_grant(owner="member1", grant_id=grant["grant_id"]) is True
    docs, manifest = export_knowledge(root_ctx, service=service)
    assert [d["document_id"] for d in docs] == ["root-doc"]
    # 非所有者不能撤销他人授权。
    grant2 = create_grant(
        owner="member1", grantee="root1", scope_type="knowledge_all",
    )
    assert revoke_grant(owner="root1", grant_id=grant2["grant_id"]) is False
    docs, _ = export_knowledge(root_ctx, service=service)
    assert {d["document_id"] for d in docs} == {
        "root-doc", "member-doc", "member-doc2",
    }


def test_expired_grant_does_not_export(grant_db, monkeypatch):
    from src.gateway.export_authorization import active_grants_for, create_grant

    grant = create_grant(
        owner="member1", grantee="root1",
        scope_type="knowledge_all", expires_in_days=1,
    )
    assert [g["grant_id"] for g in active_grants_for("root1")] == [grant["grant_id"]]
    # 把过期时间改到过去，模拟到期。
    import sqlite3

    from src.gateway.export_authorization import db_path

    with sqlite3.connect(db_path()) as conn:
        conn.execute(
            "UPDATE knowledge_export_grants SET expires_at = ? WHERE id = ?",
            ("2000-01-01T00:00:00+00:00", grant["grant_id"]),
        )
    assert active_grants_for("root1") == []


def test_org_export_requires_permission_confirm_reason(grant_db, monkeypatch):
    # api196 batch2 已删 POST /v1/accounts/org-export 端点（单人转向，
    # 组织导出 HTTP 面退役）；build_org_export_archive 保留供内部/认领
    # 面复用，范围门在下一用例。等强重定向：钉死端点函数与路由都不
    # 存在（成员/根都无从调用），请求模型默认仍是 confirm=False+
    # 空 reason（显式确认契约不回退为默认放行）。
    import src.gateway.org_export as org_export_module
    from src.gateway.org_export import OrgExportRequest

    assert not hasattr(org_export_module, "org_export")
    paths = {
        route.path
        for router in (
            org_export_module.export_router,
            org_export_module.knowledge_router,
        )
        for route in router.routes
    }
    assert not any("org-export" in path for path in paths), paths
    default = OrgExportRequest()
    assert default.confirm is False
    assert default.reason == ""


def test_org_export_archive_scope_and_manifest(grant_db, monkeypatch):
    from src.gateway.org_export import build_org_export_archive

    class _FakeManager:
        def list_all_employees(self, viewer):
            return [
                {"name": "emp-a", "owner_account_id": viewer.principal,
                 "owner_explicit": True},
                {"name": "legacy", "owner_account_id": viewer.principal,
                 "owner_explicit": False},
            ]

        def list_goals(self, viewer):
            return [
                {"goal_id": "g1", "owner_account_id": viewer.principal,
                 "owner_explicit": True},
            ]

    monkeypatch.setattr("src.gateway.ai_management.AIStateManager", _FakeManager)
    root_ctx = _ctx("root1", ("root1", "member1"), True)
    content, manifest = build_org_export_archive(
        root_ctx, reason="季度审计", knowledge_service=_FakeKnowledge(),
    )
    assert content[:2] == b"PK"
    assert manifest["authorization_source"]["permission"] == "account:org_export"
    assert manifest["authorization_source"]["reason"] == "季度审计"
    assert manifest["contents"]["member1"]["knowledge_documents"] == 2
    assert manifest["contents"]["member1"]["employees"] == 1  # 无归属员工排除
    categories = {e["category"] for e in manifest["exclusions"]}
    assert {"conversations", "memories", "credentials", "unassigned"} <= categories

    # 子树外账号拒绝。
    from fastapi import HTTPException

    with pytest.raises(HTTPException):
        build_org_export_archive(
            root_ctx, reason="x", accounts=["outsider"],
            knowledge_service=_FakeKnowledge(),
        )


def test_unassigned_listing_root_only_and_assign(grant_db, monkeypatch):
    from fastapi import HTTPException

    from src.gateway.org_export import (
        ExportClaimRequest,
        claim_export_unassigned,
        list_export_claim_items,
    )

    class _FakeManager:
        def list_goals(self, viewer):
            return [
                {"goal_id": "g-legacy", "state": "completed",
                 "owner_explicit": False},
                {"goal_id": "g-own", "state": "completed",
                 "owner_explicit": True},
            ]

        def list_all_employees(self, viewer):
            return [
                {"name": "legacy-emp", "owner_explicit": False},
                {"name": "jarvis-default", "owner_explicit": False},
            ]

        def assign_goal_owner(self, goal_id, owner):
            return goal_id == "g-legacy"

        def assign_employee_owner(self, name, owner):
            return name == "legacy-emp"

    monkeypatch.setattr("src.gateway.ai_management.AIStateManager", _FakeManager)
    # 新认领面真 root 活树判定：建真实身份树 root1/member1。
    monkeypatch.setenv("JARVIS_DATA_DIR", str(grant_db / "data"))
    from src.kernels import identity as identity_module
    from src.kernels.identity import get_identity_manager
    monkeypatch.setattr(identity_module, "_global_manager", None)
    manager = get_identity_manager()
    manager.register_root_account("root1", permissions={"*"})
    manager.create_member_account(actor="root1", principal="member1",
                                  role="operator")
    member_ctx = _ctx("member1", ("member1",), False)
    with pytest.raises(HTTPException) as exc:
        list_export_claim_items(member_ctx)
    assert exc.value.status_code == 404  # 中性，不泄露待归属区存在

    root_ctx = _ctx("root1", ("root1", "member1"), True)
    listing = list_export_claim_items(root_ctx)
    assert listing["counts"] == {"goals": 1, "employees": 1}
    result = claim_export_unassigned(
        ExportClaimRequest(kind="goal", item_id="g-legacy", owner="member1"),
        context=root_ctx,
    )
    assert result["owner"] == "member1"
    with pytest.raises(HTTPException):
        claim_export_unassigned(
            ExportClaimRequest(kind="goal", item_id="g-legacy", owner="outsider"),
            context=root_ctx,
        )


def test_explicit_owner_excludes_legacy_default_backfill():
    from src.gateway.ai_management import explicit_owner_of_entry

    assert explicit_owner_of_entry(
        {"owner_account_id": "root1", "owner_source": "legacy-default"}
    ) == ""
    assert explicit_owner_of_entry(
        {"owner_account_id": "root1", "owner_source": "manual-assign"}
    ) == "root1"
