"""后端融合第二十五批分片 A：Space 剩余面负测。

1. models.require_model_admin 无路由重复判定：与
   require_model_manager 前半 + policy._is_admin_claim 三份同判，
   且 manager 的 admin 声称不查活树 root——树外 legacy admin /
   非 root stale admin 声称可过模型写闸门（二十四批 admin-claim
   同类漏面）。根修：判定收敛 policy.admin_claim_ok 单权威
   （声称 + principal_is_root 活树门），死码 require_model_admin
   与 models 私有判定表同批删，manager 委托。
2. workbench_groups/account_settings legacy 面：分组无 space 列，
   组内 space-bound 员工即其 Space（同群聊口径）——祖先借下属
   owner、被移出成员 owner 本人仍可列/改/删/重排甲分组，同步
   collect/get/put/delete 同病且 put 可按 id 抢他人分组；
   account_settings 是整机策略文件（自助注册/闲置锁，HTTP 面
   root-only），同步面任一成员 owner 可 collect 全文、put 整档
   覆盖、delete 删除。根修：space_guard.bot_group_space_member_ok
   单权威门分组三面，account_settings 同步只给 root/standalone。
3. export_knowledge 授权共享口径：共享腿无 Space 门——授权方把
   甲 Space 文档授给非成员、被授权方被移出后、授权方被移出后，
   个人导出仍带甲全文。根修：space-bound 共享文档须授权方与
   被授权方导出时同为该 Space 成员（root 不限域），撤销/过期
   沿 active_grants_for 既有口径，legacy 共享不变。
真实 CompanySpaceStore/身份树/workbench/授权账本/HTTP，知识
服务为边界替身（行形状含 space_id 与真实 list_documents 一致）。
"""
from __future__ import annotations

import json
from types import SimpleNamespace

import pytest
from fastapi import FastAPI, HTTPException
from fastapi.testclient import TestClient

import src.kernels.identity as identity_module
from src.company_space import _reset_company_space_store, get_company_space_store
from src.gateway import account_settings
from src.gateway.account_context import (
    AccountContext,
    require_account_principal,
    require_write_account_principal,
)
from src.gateway.workbench import router as workbench_router
from src.kernels.identity import get_identity_manager
from src.sync.adapters import SyncAdapter
from src.workbench.store import _reset_workbench_store, get_workbench_store

BOSS = ("boss", ("boss", "manager", "alice", "dave", "eve"))
MANAGER = ("manager", ("manager", "alice"))
ALICE = ("alice", ("alice",))
DAVE = ("dave", ("dave",))


class FakeKnowledge:
    def __init__(self, docs):
        self.docs = docs

    def list_documents(self, limit=200, offset=0, scope=None):
        rows = []
        for doc in self.docs:
            if scope is not None and not scope.covers(
                    doc.get("owner"), doc.get("space_id")):
                continue
            rows.append({k: doc[k] for k in
                         ("document_id", "title", "source", "space_id")})
        return {"documents": rows[offset:offset + limit],
                "total": len(rows)}

    def document_chunks(self, document_id, scope=None):
        for doc in self.docs:
            if doc["document_id"] == document_id:
                return {"chunks": [{"text": doc["text"]}]}
        return {"chunks": []}


@pytest.fixture()
def env(tmp_path, monkeypatch):
    monkeypatch.setenv("JARVIS_COMPANY_SPACE_DB", str(tmp_path / "cs.db"))
    monkeypatch.setenv("JARVIS_DATA_DIR", str(tmp_path / "data"))
    monkeypatch.setenv("JARVIS_WORKSPACE_ROOT", str(tmp_path / "ws"))
    monkeypatch.setenv("JARVIS_WORKBENCH_DB", str(tmp_path / "wb.db"))
    monkeypatch.setenv("JARVIS_ACCOUNT_SETTINGS_FILE",
                       str(tmp_path / "account_settings.json"))
    monkeypatch.setenv("JARVIS_EXPORT_AUTH_DB", str(tmp_path / "grants.db"))
    monkeypatch.setattr(identity_module, "_global_manager", None)
    _reset_company_space_store()
    _reset_workbench_store()
    manager = get_identity_manager()
    manager.register_root_account("boss", permissions={"*"})
    manager.create_member_account(actor="boss", principal="manager",
                                  role="operator")
    manager.create_member_account(actor="manager", principal="alice",
                                  role="operator")
    manager.create_member_account(actor="boss", principal="dave",
                                  role="operator")
    manager.create_member_account(actor="boss", principal="eve",
                                  role="viewer")
    manager.create_human_identity("mallory", permissions={"admin"})
    store = get_company_space_store()
    company = store.create_company("公司A", owner="alice")
    space_id = company["space_id"]
    store.add_member(space_id, "dave", "member", actor="alice")
    wb = get_workbench_store()
    wb.upsert_group_for_sync("dave", {"id": "group-secret",
                                     "name": "甲机密分组"})
    wb.upsert_group_for_sync("dave", {"id": "group-legacy",
                                     "name": "乙无空间分组"})
    wb.upsert_group_for_sync("alice", {"id": "group-alice",
                                      "name": "甲所有者分组"})
    for bot_id, owner, name, group_id, bound in (
            ("bot-d", "dave", "甲成员员工", "group-secret", True),
            ("bot-d-legacy", "dave", "乙无空间员工", "group-legacy", False),
            ("bot-a", "alice", "甲所有者员工", "group-alice", True)):
        fields = {"id": bot_id, "name": name, "group_id": group_id}
        if bound:
            fields["space_id"] = space_id
            store.bind_bot(bot_id, company["company_id"])
        wb.create_bot(owner, fields)
    wb.create_group_chat("dave", "甲机密群聊", ["bot-d"])
    account_settings.set_allow_self_registration(False)
    account_settings.set_idle_lock_timeout_seconds(3600)
    knowledge = FakeKnowledge([
        {"document_id": "alice--space-doc", "owner": "alice",
         "space_id": space_id, "title": "甲机密文档", "source": "manual",
         "text": "甲知识机密全文"},
        {"document_id": "alice--legacy-doc", "owner": "alice",
         "space_id": "", "title": "乙无空间文档", "source": "manual",
         "text": "乙知识全文"},
        {"document_id": "dave--own-doc", "owner": "dave",
         "space_id": "", "title": "本人文档", "source": "manual",
         "text": "本人知识全文"},
        {"document_id": "dave--space-doc", "owner": "dave",
         "space_id": space_id, "title": "成员甲文档", "source": "manual",
         "text": "成员甲知识机密全文"},
    ])

    def ctx(viewer):
        node = manager.get_account(viewer[0])
        return AccountContext(principal=viewer[0], node=node,
                              subtree=tuple(viewer[1]), standalone=False)

    holder = {"viewer": BOSS}
    app = FastAPI()
    app.include_router(workbench_router)
    app.dependency_overrides[require_account_principal] = (
        lambda: ctx(holder["viewer"]))
    app.dependency_overrides[require_write_account_principal] = (
        lambda: ctx(holder["viewer"]))
    client = TestClient(app, raise_server_exceptions=False)
    yield {"holder": holder, "client": client, "ctx": ctx,
           "space_id": space_id, "store": store, "wb": wb,
           "knowledge": knowledge, "tmp": tmp_path}
    _reset_company_space_store()
    _reset_workbench_store()
    monkeypatch.setattr(identity_module, "_global_manager", None)


def _payload(sub, scope, roles):
    return SimpleNamespace(
        sub=sub, roles=list(roles), permissions=list(roles),
        metadata={"kind": "human", "scope": scope})


def _dump(body) -> str:
    return json.dumps(body, ensure_ascii=False)


def test_model_admin_single_authority_live_root(env):
    from src.gateway import models as models_module
    from src.gateway.models import require_model_manager

    assert not hasattr(models_module, "require_model_admin")
    assert not hasattr(models_module, "_ADMIN_ROLES")
    assert not hasattr(models_module, "_claims")
    for payload in (_payload("mallory", "L1", ["admin"]),
                    _payload("eve", "L1", ["admin"]),
                    _payload("eve", "L0", [])):
        with pytest.raises(HTTPException) as exc:
            require_model_manager(payload=payload)
        assert exc.value.status_code == 403
    # upgrade 面同判定副本一并收敛：树外/stale 声称不得 apply。
    from src.upgrade.api import require_upgrade_admin, require_upgrade_viewer

    for payload in (_payload("mallory", "L1", ["admin"]),
                    _payload("eve", "L0", [])):
        with pytest.raises(HTTPException) as exc:
            require_upgrade_admin(payload=payload)
        assert exc.value.status_code == 403
        assert require_upgrade_viewer(payload=payload)[1] is False
    # 无 scope 的显式 admin 角色声称：活树 root 过、树外拒。
    boss_admin = _payload("boss", "", ["admin"])
    assert require_model_manager(payload=boss_admin) is boss_admin
    with pytest.raises(HTTPException):
        require_model_manager(payload=_payload("mallory", "", ["admin"]))
    boss = _payload("boss", "L0", ["*"])
    assert require_upgrade_admin(payload=boss) == "boss"
    assert require_model_manager(payload=boss) is boss
    dave = _payload("dave", "L1", ["account:read"])
    assert require_model_manager(payload=dave) is dave


def test_workbench_groups_and_account_settings_space_gated(env):
    c = env["client"]
    wb = env["wb"]
    env["holder"]["viewer"] = MANAGER
    body = c.get("/v1/workbench/groups").json()
    assert "甲所有者分组" not in _dump(body), body
    assert c.patch("/v1/workbench/groups/group-alice",
                   json={"name": "越权改名"}).status_code == 404
    assert c.delete("/v1/workbench/groups/group-alice").status_code == 404
    assert wb.get_group(["alice"], "group-alice")["name"] == "甲所有者分组"
    assert env["store"].remove_member(env["space_id"], "dave",
                                       actor="alice")
    env["holder"]["viewer"] = DAVE
    body = c.get("/v1/workbench/groups").json()
    assert "甲机密分组" not in _dump(body), body
    assert "乙无空间分组" in _dump(body), body
    assert c.patch("/v1/workbench/groups/group-secret",
                   json={"name": "越权改名"}).status_code == 404
    assert c.delete("/v1/workbench/groups/group-secret").status_code == 404
    assert c.post("/v1/workbench/groups/reorder",
                  json={"ids": ["group-secret", "group-legacy"]}
                  ).status_code == 200
    assert wb.get_group(["dave"], "group-secret")["name"] == "甲机密分组"
    assert wb.get_group(["dave"], "group-secret")["order_index"] == 0
    dave = SyncAdapter("dave", workbench=wb)
    live = {e["id"] for e in dave.collect("workbench_groups")
            if not e.get("deleted")}
    assert live == {"group-legacy"}, live
    assert dave.get("workbench_groups", "group-secret") is None
    dave.put("workbench_groups", {"id": "group-secret", "updated_at": "",
                                  "payload": {"name": "越权改名"}})
    dave.put("workbench_groups", {"id": "group-alice", "updated_at": "",
                                  "payload": {"name": "抢组改名"}})
    dave.delete("workbench_groups", "group-secret")
    assert wb.get_group(["dave"], "group-secret")["name"] == "甲机密分组"
    assert wb.get_group(["alice"], "group-alice")["name"] == "甲所有者分组"
    assert "allow_self_registration" not in _dump(
        dave.collect("account_settings"))
    assert dave.get("account_settings", "account_settings") is None
    dave.put("account_settings", {
        "id": "account_settings", "updated_at": "",
        "payload": {"allow_self_registration": True,
                    "idle_lock_timeout_seconds": 0}})
    assert account_settings.allow_self_registration() is False
    assert account_settings.idle_lock_timeout_seconds() == 3600
    dave.delete("account_settings", "account_settings")
    assert account_settings.allow_self_registration() is False
    # 备份 self 导出同门：甲分组/群聊名不进包，legacy 分组不变。
    from src.gateway.account_backup import _collect_workbench

    payload = _collect_workbench(["dave"], False)["payload"]
    assert "甲机密分组" not in _dump(payload), payload
    assert "甲机密群聊" not in _dump(payload), payload
    assert "乙无空间分组" in _dump(payload), payload
    boss = SyncAdapter("boss", workbench=wb)
    settings = [e for e in boss.collect("account_settings")
                if not e.get("deleted")]
    assert settings and settings[0]["payload"][
        "allow_self_registration"] is False
    env["holder"]["viewer"] = ALICE
    assert "甲所有者分组" in _dump(c.get("/v1/workbench/groups").json())
    env["holder"]["viewer"] = BOSS
    assert "甲机密分组" in _dump(c.get("/v1/workbench/groups").json())


def test_export_knowledge_shared_grant_space_gated(env):
    from src.gateway.data_portability import export_knowledge
    from src.gateway.export_authorization import create_grant, revoke_grant

    svc = env["knowledge"]
    grant = create_grant(owner="alice", grantee="dave",
                         scope_type="knowledge_all")
    docs, manifest = export_knowledge(env["ctx"](DAVE), service=svc)
    texts = _dump(docs)
    assert "甲知识机密全文" in texts and "乙知识全文" in texts, texts
    assert manifest["shared_documents"] == 2
    assert env["store"].remove_member(env["space_id"], "dave",
                                       actor="alice")
    docs, manifest = export_knowledge(env["ctx"](DAVE), service=svc)
    texts = _dump(docs)
    assert "甲知识机密" not in texts, texts
    assert "乙知识全文" in texts and "本人知识全文" in texts, texts
    assert manifest["shared_documents"] == 1
    create_grant(owner="alice", grantee="manager",
                 scope_type="knowledge_all")
    docs, _ = export_knowledge(env["ctx"](MANAGER), service=svc)
    assert "甲知识机密" not in _dump(docs), docs
    # 授权方被移出后其授权不再带出甲文档（dave 授 alice 后被移出）。
    env["store"].add_member(env["space_id"], "dave", "member",
                            actor="alice")
    create_grant(owner="dave", grantee="alice",
                 scope_type="knowledge_all")
    docs, _ = export_knowledge(env["ctx"](ALICE), service=svc)
    assert "成员甲知识机密全文" in _dump(docs), docs
    assert env["store"].remove_member(env["space_id"], "dave",
                                       actor="alice")
    docs, _ = export_knowledge(env["ctx"](ALICE), service=svc)
    assert "成员甲知识机密" not in _dump(docs), docs
    docs, _ = export_knowledge(env["ctx"](DAVE), service=svc)
    assert "甲知识机密" not in _dump(docs), docs
    assert revoke_grant(owner="alice", grant_id=grant["grant_id"]) is True
    docs, manifest = export_knowledge(env["ctx"](DAVE), service=svc)
    assert "乙知识全文" not in _dump(docs), docs
    assert manifest["shared_documents"] == 0
    create_grant(owner="alice", grantee="boss",
                 scope_type="knowledge_all")
    docs, _ = export_knowledge(env["ctx"](BOSS), service=svc)
    assert "甲知识机密全文" in _dump(docs), docs
