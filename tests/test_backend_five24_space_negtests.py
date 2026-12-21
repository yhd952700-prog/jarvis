"""后端融合第二十四批分片 A：Space 负测（admin 声称活树门 + files 产物 + erasure）。

二十三批登记口径核结论与新面（避十五至二十三批已修面）：
1. radar/simulation/memory-sleep 的 admin-claim 门不是真 root 门：
   require_admin_principal 只看令牌声称（admin/owner 角色或 L0），
   不查活账号树。账号树内成员正常签发拿不到该声称（角色预设只有
   account:*/model:*、scope 按 depth），祖先/被移出成员进不去；
   但树外 legacy 人类身份（permissions 含 admin/owner、无账号
   节点）登录仍签出 admin 声称，可读任意 Space 的 radar findings/
   twin 条目/sleep 计数并触发 ingest/scan/twin 写删——与
   account_context「树已存在时树外主体非 root」口径冲突。
   require_write_principal 的 admin 快捷与 principal_may_write
   的「无节点即独立根」同病。根修收敛 space_guard.principal_is_root
   单权威：有树时 admin 声称还须活节点为 root；无树 legacy
   standalone 与 root 不回退。
2. account_backup files 产物无 Space 绑定列：产物归属索引只剩
   owner，goal 指派 space-bound 员工时被移出成员 self 导出仍带走
   甲产物全文（collect/stream 两路），data_portability 工作区
   文件与 a3s 文件清单同病。根修：产物->goal 索引 +
   space_guard.artifact_goals_space_member_ok 单权威判定。
3. account_erasure 销毁面只认 owner：被移出成员删自己数据时连带
   删甲 Space 的会话/记忆/决定/知识/目标（员工面十七批已门）。
   根修同口径过滤，成员在位/root/legacy 擦除不变。
登记无缺口：automation gate 已验 membership（十一批）、
be_suggest_c status 全局 webhook 计数低敏、governance/distill/
channels root 门、audit/identity 账号范围过滤。
真实 CompanySpaceStore/身份树/workbench/SQLite/HTTP，无业务 Mock
（知识服务为边界替身，行形状含 space_id 与真实一致）。
"""
from __future__ import annotations

import io
import json
import sqlite3
from types import SimpleNamespace

import pytest
from fastapi import FastAPI, HTTPException
from fastapi.testclient import TestClient

import src.ai.conversation_store as conv_module
import src.kernels.identity as identity_module
import src.kernels.memory as memory_module
from src.ai import opportunity_radar as radar
from src.company_space import _reset_company_space_store, get_company_space_store
from src.gateway import a3s, account_backup as ab, account_erasure
from src.gateway import data_portability as dp
from src.gateway import memory_sleep_api, radar_api, simulation_api
from src.gateway.account_context import AccountContext
from src.gateway.ai_management import AIStateManager
from src.gateway.policy import (
    principal_may_write,
    require_admin_principal,
    require_bearer_payload,
    require_write_principal,
)
from src.kernels.identity import get_identity_manager
from src.workbench.store import _reset_workbench_store, get_workbench_store


def _ctx(principal):
    node = get_identity_manager().get_account(principal)
    return AccountContext(principal=principal, node=node,
                          subtree=(principal,), standalone=False)


def _payload(sub, scope, roles):
    return SimpleNamespace(
        sub=sub, roles=list(roles), permissions=list(roles),
        metadata={"kind": "human", "scope": scope})


@pytest.fixture()
def env(tmp_path, monkeypatch):
    monkeypatch.setenv("JARVIS_COMPANY_SPACE_DB", str(tmp_path / "cs.db"))
    monkeypatch.setenv("JARVIS_DATA_DIR", str(tmp_path / "data"))
    monkeypatch.setenv("JARVIS_WORKSPACE_ROOT", str(tmp_path / "ws"))
    monkeypatch.setenv("JARVIS_WORKBENCH_DB", str(tmp_path / "wb.db"))
    monkeypatch.setenv("JARVIS_ACCOUNT_MEMORY_DB", str(tmp_path / "am.db"))
    monkeypatch.setenv("CONVERSATION_DB_PATH", str(tmp_path / "conv.db"))
    monkeypatch.setenv("MEMORY_DB_PATH", str(tmp_path / "kernel.db"))
    monkeypatch.setenv("JARVIS_RADAR_STORE", str(tmp_path / "radar.json"))
    (tmp_path / "ws").mkdir(parents=True, exist_ok=True)
    monkeypatch.setattr(identity_module, "_global_manager", None)
    monkeypatch.setattr(memory_module, "_global_kernel", None)
    AIStateManager._instance = None
    _reset_company_space_store()
    _reset_workbench_store()
    conv_module._conversation_store = None
    manager = get_identity_manager()
    manager.register_root_account("boss", permissions={"*"})
    manager.create_member_account(actor="boss", principal="alice",
                                  role="operator")
    manager.create_member_account(actor="boss", principal="dave",
                                  role="operator")
    # 树外 legacy 人类身份：admin 权限、无账号节点（老部署残留形）
    manager.create_human_identity("mallory", permissions={"admin"})
    store = get_company_space_store()
    company = store.create_company("公司A", owner="alice")
    space_id = company["space_id"]
    store.add_member(space_id, "dave", "member", actor="alice")
    wb = get_workbench_store()
    wb.create_bot("dave", {"id": "bot-d", "name": "甲公司机密员工",
                           "company_id": company["company_id"],
                           "space_id": space_id})
    store.bind_bot("bot-d", company["company_id"])
    # 目标 + 产物：甲 goal 指派 space-bound 员工，乙 goal 无绑定
    goals = {
        "goal-d": {"owner_account_id": "dave", "title": "甲公司机密目标",
                   "assigned_agent": "bot-d", "tasks": [],
                   "artifacts": ["a-secret.md"],
                   "artifact_owners": {"a-secret.md": "dave"}},
        "goal-legacy": {"owner_account_id": "dave", "title": "乙无空间目标",
                        "tasks": [], "artifacts": ["b-legacy.md"],
                        "artifact_owners": {"b-legacy.md": "dave"}},
    }
    goals_path = ab._goals_store_path()
    import os
    os.makedirs(os.path.dirname(goals_path), exist_ok=True)
    with open(goals_path, "w", encoding="utf-8") as fh:
        json.dump(goals, fh, ensure_ascii=False)
    (tmp_path / "ws" / "a-secret.md").write_text("甲产物全文", encoding="utf-8")
    (tmp_path / "ws" / "b-legacy.md").write_text("乙产物全文", encoding="utf-8")
    yield {"space_id": space_id, "store": store, "tmp": tmp_path}
    AIStateManager._instance = None
    conv_module._conversation_store = None
    _reset_company_space_store()
    _reset_workbench_store()


def _remove_dave(env):
    assert env["store"].remove_member(env["space_id"], "dave", actor="alice")


def test_admin_claim_requires_live_root(env):
    space_id = env["space_id"]
    radar.ingest_signal(space_id=space_id, kind="price", label="甲信号",
                        values=[1.0, 2.0])
    app = FastAPI()
    app.include_router(radar_api.router)
    app.include_router(simulation_api.router)
    app.include_router(memory_sleep_api.router)
    holder = {"payload": _payload("mallory", "L1", ["admin"])}
    app.dependency_overrides[require_bearer_payload] = lambda: holder["payload"]
    client = TestClient(app, raise_server_exceptions=False)
    # 树外 legacy admin 声称：三面全拒、零副作用
    assert client.get("/v1/radar/findings",
                      params={"space_id": space_id}).status_code == 403
    assert client.get("/v1/radar/status",
                      params={"space_id": space_id}).status_code == 403
    resp = client.post("/v1/radar/signals", json={
        "space_id": space_id, "kind": "price", "label": "注入信号",
        "values": [3.0]})
    assert resp.status_code == 403
    assert radar.status(space_id=space_id)["signals"] == 1
    assert client.post("/v1/radar/scan").status_code == 403
    assert client.get("/v1/simulation/twin",
                      params={"space_id": space_id}).status_code == 403
    resp = client.post("/v1/simulation/twin/entries", json={
        "kind": "boundary", "text": "注入条目", "consent": True,
        "space_id": space_id})
    assert resp.status_code == 403
    assert client.delete("/v1/simulation/twin/entries/x",
                         params={"space_id": space_id}).status_code == 403
    assert client.get("/v1/memory/sleep-status",
                      params={"space_id": space_id}).status_code == 403
    # 被移出成员 / 祖先非成员即便带 stale admin 声称也进不去
    _remove_dave(env)
    for sub in ("dave", "alice"):
        holder["payload"] = _payload(sub, "L1", ["admin"])
        assert client.get(
            "/v1/radar/findings",
            params={"space_id": space_id}).status_code == 403
        with pytest.raises(HTTPException) as exc:
            require_admin_principal(payload=holder["payload"])
        assert exc.value.status_code == 403
    # 普通成员正常声称本来就进不去（证据登记）
    holder["payload"] = _payload("dave", "L1", ["account:read"])
    assert client.get("/v1/radar/status").status_code == 403
    # write 面同病：树外 admin 不得借声称/无节点写全局
    with pytest.raises(HTTPException):
        require_write_principal(payload=_payload("mallory", "L1", ["admin"]))
    assert principal_may_write("mallory") is False
    assert principal_may_write("dave") is True  # operator 写作用域不变
    # root 不回退（含脚本令牌 human: 前缀形）
    holder["payload"] = _payload("boss", "L0", ["*"])
    assert client.get("/v1/radar/status",
                      params={"space_id": space_id}).status_code == 200
    assert client.get("/v1/simulation/twin",
                      params={"space_id": space_id}).status_code == 200
    assert client.get("/v1/memory/sleep-status",
                      params={"space_id": space_id}).status_code == 200
    assert require_admin_principal(
        payload=_payload("human:boss", "L0", [])) == "human:boss"


def test_admin_claim_standalone_legacy_unchanged(env, monkeypatch):
    # 无账号树老部署：admin/L0 声称仍是机主面（standalone 不回退）
    monkeypatch.setattr(identity_module, "_global_manager", None)
    assert require_admin_principal(
        payload=_payload("legacy-owner", "L1", ["admin"])) == "legacy-owner"
    assert require_admin_principal(
        payload=_payload("legacy-owner", "L0", [])) == "legacy-owner"
    assert principal_may_write("legacy-owner") is True


def test_files_artifact_space_gate(env):
    # 成员在位：甲产物可带走（口径不变）
    entries, _, _ = ab._collect_files(principals=["dave"],
                                      include_public=False)
    assert {e["path"] for e in entries} == {"a-secret.md", "b-legacy.md"}
    _remove_dave(env)
    entries, _, _ = ab._collect_files(principals=["dave"],
                                      include_public=False)
    assert {e["path"] for e in entries} == {"b-legacy.md"}
    buf = io.BytesIO()
    ab._stream_files_value(buf, principals=["dave"], include_public=False)
    text = buf.getvalue().decode()
    assert "a-secret.md" not in text and "b-legacy.md" in text
    files, _manifest = dp.collect_workspace_files(_ctx("dave"))
    assert {e["path"] for e in files} == {"b-legacy.md"}
    assert {e["path"] for e in a3s.collect_file_list("dave")} == \
        {"b-legacy.md"}
    # root 整树导出不变
    entries, _, _ = ab._collect_files(
        principals=["boss", "alice", "dave"], include_public=True)
    assert "a-secret.md" in {e["path"] for e in entries}


class _FakeKnowledgeService:
    def __init__(self, space_id):
        self.docs = {
            "dave--doc-a": {"document_id": "dave--doc-a",
                            "title": "甲机密文档", "space_id": space_id},
            "dave--doc-legacy": {"document_id": "dave--doc-legacy",
                                 "title": "乙无空间文档", "space_id": ""},
        }

    def list_documents(self, limit=200, offset=0, scope=None):
        rows = [d for d in self.docs.values()
                if scope is None or scope.covers("dave", d["space_id"])]
        return {"documents": rows[offset:offset + limit],
                "total": len(rows)}

    def delete_document(self, document_id, scope=None):
        self.docs.pop(document_id, None)
        return {"document_id": document_id, "deleted": True}


def test_erasure_space_gate(env):
    space_id = env["space_id"]
    # 账号记忆 + 决定（甲/乙各一）
    conn = sqlite3.connect(env["tmp"] / "am.db")
    conn.execute("CREATE TABLE account_memory_entries (id TEXT, owner TEXT,"
                 " text TEXT, source TEXT, tags TEXT, created_at TEXT,"
                 " space_id TEXT, legacy_registered_at TEXT)")
    conn.execute("CREATE TABLE account_memory_decisions (id TEXT,"
                 " owner TEXT, bot_id TEXT, trigger TEXT, action TEXT,"
                 " hits INTEGER, created_at TEXT, updated_at TEXT,"
                 " space_id TEXT)")
    for row_id, sp in (("am-a", space_id), ("am-legacy", "")):
        conn.execute("INSERT INTO account_memory_entries VALUES"
                     " (?,?,?,?,?,?,?,?)",
                     (row_id, "dave", row_id, "", "[]", "2026-12-19", sp,
                      None))
    for row_id, sp in (("dec-a", space_id), ("dec-legacy", "")):
        conn.execute("INSERT INTO account_memory_decisions VALUES"
                     " (?,?,?,?,?,?,?,?,?)",
                     (row_id, "dave", "", "t", "a", 0, "2026-12-19",
                      "2026-12-19", sp))
    conn.commit(); conn.close()
    # 会话（甲 workbench 会话 + 乙个人会话）
    conv = conv_module.get_conversation_store()
    conv.append_turn("jarvis-dave-workbench-bot-d", 1, "甲问题", "甲回答",
                     owner_principal="dave")
    conv.append_turn("jarvis-dave-default", 1, "乙问题", "乙回答",
                     owner_principal="dave")
    conv.backfill_chat_session_space_ids()
    knowledge = _FakeKnowledgeService(space_id)
    _remove_dave(env)
    result = account_erasure.erase_my_data(
        _ctx("dave"), knowledge_service=knowledge)
    deleted = result["deleted"]
    assert deleted["conversations"] == 1
    assert deleted["memories"] == 1
    assert deleted["decisions"] == 1
    assert deleted["knowledge_documents"] == 1
    assert deleted["goals"] == 1
    # 甲数据一行不少，乙数据已删
    assert set(knowledge.docs) == {"dave--doc-a"}
    conn = sqlite3.connect(env["tmp"] / "am.db")
    assert {r[0] for r in conn.execute(
        "SELECT id FROM account_memory_entries")} == {"am-a"}
    assert {r[0] for r in conn.execute(
        "SELECT id FROM account_memory_decisions")} == {"dec-a"}
    conn.close()
    goals = json.loads(open(ab._goals_store_path(),
                            encoding="utf-8").read())
    assert set(goals) == {"goal-d"}
    remaining = conv.list_session_ids("dave", [], False)
    assert any("bot-d" in s for s in remaining)
    assert not any(s.endswith("default") for s in remaining)
    row = conv.get_chat_session("workbench-bot-d", "dave")
    assert row is not None and row.get("space_id") == space_id
