"""后端融合第二十三批分片 A：Space 负测（导出面 + mock 用量写面）。

新面（避十五至二十二批已修面）：
1. account_backup scope=self 导出只认 owner：被移出成员仍把甲
   Space 绑定的员工/目标/知识向量/工作台 Bot/企业文档/长期记忆/
   账号记忆/内核记忆全文打进迁移包（collect 与 stream 两路同病）。
2. data_portability 个人导出同病：collect_bots / collect_memories /
   export_knowledge（自有）/ collect_enterprise_knowledge /
   collect_conversations 只认 owner，本人被移出后仍带走甲数据。
3. cost metering mock-usage 写面无员工 Space 门（cap 读面二十批
   已门）：任一已认证成员可给甲 Space 员工写 mock 用量进账本。
根修收敛 space_guard 单权威（entity/agent/goal_space_member_ok +
principal_is_root），过滤/中性 404/零副作用；root/成员/legacy
口径不变。真实 CompanySpaceStore/身份树/workbench/SQLite 落盘。
登记不硬改：radar/simulation/memory-sleep admin-claim 面
（admin/owner/L0 才进，口径存疑）、dispatch/status 全局计数、
workbench_groups/account_settings 无 Space 绑定 legacy 面、
account_backup files 产物无 Space 绑定列、export_knowledge
§5 授权共享文档（原所有者显式授权）。
"""
from __future__ import annotations

import io
import json
import sqlite3

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

import src.kernels.identity as identity_module
from src.company_space import _reset_company_space_store, get_company_space_store
from src.gateway import account_backup as ab
from src.gateway import cost_metering_api, data_portability as dp
from src.gateway.account_context import AccountContext, require_account_principal
from src.kernels.identity import get_identity_manager
from src.workbench.store import _reset_workbench_store, get_workbench_store


def _ctx(principal, subtree, is_root=False):
    node = get_identity_manager().get_account(principal)
    return AccountContext(principal=principal, node=node,
                          subtree=tuple(subtree), standalone=False)


@pytest.fixture()
def env(tmp_path, monkeypatch):
    monkeypatch.setenv("JARVIS_COMPANY_SPACE_DB", str(tmp_path / "cs.db"))
    monkeypatch.setenv("JARVIS_DATA_DIR", str(tmp_path / "data"))
    monkeypatch.setenv("JARVIS_WORKSPACE_ROOT", str(tmp_path / "ws"))
    monkeypatch.setenv("JARVIS_WORKBENCH_DB", str(tmp_path / "wb.db"))
    monkeypatch.setenv("JARVIS_KNOWLEDGE_DB", str(tmp_path / "knowledge.db"))
    monkeypatch.setenv("JARVIS_KNOWLEDGE_ENTERPRISE_DB", str(tmp_path / "kb.db"))
    monkeypatch.setenv("JARVIS_KNOWLEDGE_MEMORY_DB", str(tmp_path / "kbm.db"))
    monkeypatch.setenv("JARVIS_ACCOUNT_MEMORY_DB", str(tmp_path / "am.db"))
    monkeypatch.setenv("MEMORY_DB_PATH", str(tmp_path / "kernel.db"))
    monkeypatch.setenv("PERSONAL_CONTEXT_DB_PATH", str(tmp_path / "pc.db"))
    monkeypatch.setenv("JARVIS_MOCK_METERING", "1")
    (tmp_path / "ws").mkdir(parents=True, exist_ok=True)
    monkeypatch.setattr(identity_module, "_global_manager", None)
    _reset_company_space_store()
    _reset_workbench_store()
    manager = get_identity_manager()
    manager.register_root_account("boss", permissions={"*"})
    manager.create_member_account(actor="boss", principal="alice",
                                  role="operator")
    manager.create_member_account(actor="boss", principal="dave",
                                  role="operator")
    store = get_company_space_store()
    company = store.create_company("公司A", owner="alice")
    space_id = company["space_id"]
    store.add_member(space_id, "dave", "member", actor="alice")
    wb = get_workbench_store()
    for bot_id, owner, name, bound in (
            ("bot-d", "dave", "甲公司机密员工", True),
            ("bot-d-legacy", "dave", "乙无空间员工", False),
            ("bot-boss", "boss", "主人名下甲员工", True)):
        fields = {"id": bot_id, "name": name, "job": "研究"}
        if bound:
            fields["space_id"] = space_id
            store.bind_bot(bot_id, company["company_id"])
        wb.create_bot(owner, fields)
    # 员工库（jarvis_employees.json）：dave 名下甲绑定员工 + 无空间员工
    employees = {"employees": {
        "bot-d": {"employee_id": "bot-d", "name": "甲公司机密员工",
                  "owner_account_id": "dave"},
        "emp-legacy": {"employee_id": "emp-legacy", "name": "乙无空间员工",
                       "owner_account_id": "dave"},
    }}
    (tmp_path / "ws" / "jarvis_employees.json").write_text(
        json.dumps(employees, ensure_ascii=False), encoding="utf-8")
    # 目标库
    goals = {
        "goal-d": {"owner_account_id": "dave", "title": "甲公司机密目标",
                   "assigned_agent": "bot-d", "tasks": []},
        "goal-legacy": {"owner_account_id": "dave", "title": "乙无空间目标",
                        "tasks": []},
    }
    goals_path = ab._goals_store_path()
    import os
    os.makedirs(os.path.dirname(goals_path), exist_ok=True)
    with open(goals_path, "w", encoding="utf-8") as fh:
        json.dump(goals, fh, ensure_ascii=False)
    # 知识向量库
    conn = sqlite3.connect(tmp_path / "knowledge.db")
    conn.execute("CREATE TABLE knowledge_vectors (doc_id TEXT, embedding TEXT,"
                 " metadata TEXT, updated_at TEXT)")
    conn.execute("CREATE TABLE knowledge_document_hashes"
                 " (content_hash TEXT, document_id TEXT, created_at TEXT)")
    for doc_id, title, sp in (("doc-a", "甲机密文档", space_id),
                              ("doc-legacy", "乙无空间文档", "")):
        meta = {"owner_account_id": "dave", "document_id": doc_id,
                "title": title, "space_id": sp}
        conn.execute("INSERT INTO knowledge_vectors VALUES (?,?,?,?)",
                     (doc_id, "[]", json.dumps(meta), "2026-12-19"))
        conn.execute("INSERT INTO knowledge_document_hashes VALUES (?,?,?)",
                     ("h-" + doc_id, doc_id, "2026-12-19"))
    conn.commit(); conn.close()
    # 企业知识库 + 长期记忆
    conn = sqlite3.connect(tmp_path / "kb.db")
    conn.execute("CREATE TABLE kb_categories (id TEXT, name TEXT,"
                 " parent_id TEXT, path TEXT, description TEXT,"
                 " visibility TEXT, created_by TEXT, space_id TEXT,"
                 " system INTEGER, sort_order INTEGER, created_at TEXT,"
                 " updated_at TEXT)")
    conn.execute("CREATE TABLE kb_documents (id TEXT, owner TEXT,"
                 " space_id TEXT, project_id TEXT, category_id TEXT,"
                 " doc_key TEXT, title TEXT, current_version INTEGER,"
                 " source_type TEXT, source_ref TEXT, origin_filename TEXT,"
                 " mime TEXT, visibility TEXT, tags TEXT, description TEXT,"
                 " expires_at TEXT, expiry_notice_days INTEGER, status TEXT,"
                 " created_at TEXT, updated_at TEXT, deleted_at TEXT)")
    conn.execute("CREATE TABLE kb_document_versions (id TEXT,"
                 " document_id TEXT, version INTEGER, content_hash TEXT,"
                 " extracted_text TEXT, chunk_count INTEGER, file_path TEXT,"
                 " origin_filename TEXT, mime TEXT, size_bytes INTEGER,"
                 " text_source TEXT, note TEXT, created_by TEXT,"
                 " created_at TEXT)")
    conn.execute("CREATE TABLE kb_chunks (id TEXT, document_id TEXT,"
                 " version INTEGER, chunk_index INTEGER, text TEXT,"
                 " heading_path TEXT, page INTEGER)")
    for doc_id, title, sp in (("kb-a", "甲企业机密文档", space_id),
                              ("kb-legacy", "乙无空间企业文档", "")):
        conn.execute(
            "INSERT INTO kb_documents VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,"
            "?,?,?,?,?,?,?,?)",
            (doc_id, "dave", sp, "", "", doc_id, title, 1, "upload", "",
             "", "", "private", "", "", None, None, "active",
             "2026-12-19", "2026-12-19", None))
        conn.execute(
            "INSERT INTO kb_document_versions VALUES (?,?,?,?,?,?,?,?,?,"
            "?,?,?,?,?)",
            ("v-" + doc_id, doc_id, 1, "h", title + "全文", 1, "", "", "",
             0, "", "", "dave", "2026-12-19"))
        conn.execute("INSERT INTO kb_chunks VALUES (?,?,?,?,?,?,?)",
                     ("c-" + doc_id, doc_id, 1, 0, title + "全文", "", 1))
    conn.commit(); conn.close()
    conn = sqlite3.connect(tmp_path / "kbm.db")
    conn.execute("CREATE TABLE lt_memories (id TEXT, owner TEXT,"
                 " space_id TEXT, project_id TEXT, employee_id TEXT,"
                 " scope TEXT, title TEXT, content TEXT, source TEXT,"
                 " source_ref TEXT, tags TEXT, confidence REAL,"
                 " expires_at TEXT, created_at TEXT, updated_at TEXT,"
                 " deleted_at TEXT)")
    conn.execute("CREATE TABLE lt_memory_revisions (id TEXT, memory_id TEXT,"
                 " revision INTEGER, title TEXT, content TEXT, source TEXT,"
                 " tags TEXT, edited_by TEXT, created_at TEXT)")
    for mem_id, title, sp in (("mem-a", "甲长期机密记忆", space_id),
                              ("mem-legacy", "乙无空间长期记忆", "")):
        conn.execute(
            "INSERT INTO lt_memories VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (mem_id, "dave", sp, "", "", "private", title, title + "全文",
             "", "", "", 1.0, None, "2026-12-19", "2026-12-19", None))
    conn.commit(); conn.close()
    # 账号记忆 + 内核记忆
    conn = sqlite3.connect(tmp_path / "am.db")
    conn.execute("CREATE TABLE account_memory_entries (id TEXT, owner TEXT,"
                 " text TEXT, source TEXT, tags TEXT, created_at TEXT,"
                 " space_id TEXT, legacy_registered_at TEXT)")
    conn.execute("CREATE TABLE account_memory_custody (owner TEXT,"
                 " enabled INTEGER, updated_at TEXT, updated_by TEXT)")
    for entry_id, text, sp in (("am-a", "甲账号机密记忆", space_id),
                               ("am-legacy", "乙无空间账号记忆", "")):
        conn.execute("INSERT INTO account_memory_entries VALUES"
                     " (?,?,?,?,?,?,?,?)",
                     (entry_id, "dave", text, "", "[]", "2026-12-19", sp,
                      None))
    conn.commit(); conn.close()
    conn = sqlite3.connect(tmp_path / "kernel.db")
    conn.execute("CREATE TABLE memory_entries (key_hash TEXT, entry_id TEXT,"
                 " key TEXT, value TEXT, tier TEXT, scope TEXT,"
                 " created_at TEXT, expires_at TEXT, tags TEXT,"
                 " correlation_id TEXT, access_count INTEGER,"
                 " last_accessed TEXT, provenance TEXT, space_id TEXT,"
                 " legacy_registered_at TEXT)")
    for entry_id, sp in (("k-a", space_id), ("k-legacy", "")):
        conn.execute(
            "INSERT INTO memory_entries VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            ("h", entry_id, "jarvis-dave:" + entry_id,
             "甲内核机密记忆" if sp else "乙无空间内核记忆",
             "", "", "2026-12-19", None, "[]", "", 0, "", "", sp, None))
    conn.commit(); conn.close()
    return {"space_id": space_id, "store": store, "tmp": tmp_path}


def _remove_dave(env):
    assert env["store"].remove_member(env["space_id"], "dave", actor="alice")


def test_account_backup_self_export_space_gate(env):
    # 成员在位：甲数据可导出（口径不变）
    bots = ab._collect_workbench(["dave"], False)["payload"]["bots"]
    assert {b["id"] for b in bots} == {"bot-d", "bot-d-legacy"}
    _remove_dave(env)
    # 被移出后 self 导出：甲绑定数据全过滤，legacy 保留
    employees = ab._collect_employees(["dave"], False)
    assert {e["employee_id"] for e in employees} == {"emp-legacy"}
    goals = ab._collect_goals(["dave"], False)["payload"]
    assert set(goals) == {"goal-legacy"}
    knowledge = ab._collect_knowledge(["dave"], False)["payload"]
    assert {json.loads(v["metadata"])["document_id"]
            for v in knowledge["vectors"]} == {"doc-legacy"}
    assert {h["document_id"] for h in knowledge["hashes"]} == {"doc-legacy"}
    wb_payload = ab._collect_workbench(["dave"], False)["payload"]
    assert {b["id"] for b in wb_payload["bots"]} == {"bot-d-legacy"}
    kb = ab._collect_knowledge_enterprise(["dave"], False)["payload"]
    assert {d["id"] for d in kb["documents"]} == {"kb-legacy"}
    assert {m["id"] for m in kb["memories"]} == {"mem-legacy"}
    stores = ab._collect_stores(["dave"], False)["payload"]
    assert {e["id"] for e in stores["memory"]["entries"]} == {"am-legacy"}
    assert {e["entry_id"] for e in stores["kernel_memory"]["entries"]} == \
        {"k-legacy"}
    # stream 路同口径
    buf = io.BytesIO()
    ab._stream_goals_value(buf, ["dave"], False)
    assert "甲公司机密目标" not in buf.getvalue().decode()
    buf = io.BytesIO()
    ab._stream_knowledge_value(buf, ["dave"], False)
    assert "甲机密文档" not in buf.getvalue().decode()
    buf = io.BytesIO()
    ab._stream_workbench_value(buf, ["dave"], False)
    assert "甲公司机密员工" not in buf.getvalue().decode()
    buf = io.BytesIO()
    ab._stream_knowledge_enterprise_value(buf, ["dave"], False)
    text = buf.getvalue().decode()
    assert "甲企业机密文档" not in text and "甲长期机密记忆" not in text
    buf = io.BytesIO()
    ab._stream_stores_sections(buf, ["dave"], False)
    text = buf.getvalue().decode()
    assert "甲账号机密记忆" not in text and "甲内核机密记忆" not in text
    # root 整树（include_public）与 root self 口径不变
    bots = ab._collect_workbench(["boss", "alice", "dave"], True)["payload"]
    assert "bot-d" in {b["id"] for b in bots["bots"]}
    boss_bots = ab._collect_workbench(["boss"], False)["payload"]["bots"]
    assert {b["id"] for b in boss_bots} == {"bot-boss"}


class _FakeKnowledgeService:
    def __init__(self, space_id):
        self.docs = [
            {"document_id": "dave--doc-a", "title": "甲机密文档",
             "source": "", "space_id": space_id},
            {"document_id": "dave--doc-legacy", "title": "乙无空间文档",
             "source": "", "space_id": ""},
        ]

    def list_documents(self, limit=200, offset=0, scope=None):
        rows = [d for d in self.docs
                if scope is None or scope.covers("dave", d["space_id"])]
        return {"documents": rows[offset:offset + limit],
                "total": len(rows)}

    def document_chunks(self, document_id, scope=None):
        return {"chunks": [{"text": document_id + "全文"}]}


def test_data_portability_export_space_gate(env, monkeypatch):
    _remove_dave(env)
    ctx = _ctx("dave", ["dave"])
    bots = dp.collect_bots(ctx)
    assert {b["id"] for b in bots} == {"bot-d-legacy"}
    memories = dp.collect_memories("dave")
    assert {m["id"] for m in memories} == {"am-legacy"}
    docs, manifest = dp.export_knowledge(
        ctx, service=_FakeKnowledgeService(env["space_id"]))
    assert {d["document_id"] for d in docs} == {"doc-legacy"}
    assert manifest["documents"] == 1
    # root 本人 Bot 口径不变
    boss_bots = dp.collect_bots(_ctx("boss", ["boss", "alice", "dave"], True))
    assert {b["id"] for b in boss_bots} == {"bot-boss"}


def test_mock_usage_write_space_gate(env, monkeypatch):
    recorded = []
    import src.cost.metering as metering
    monkeypatch.setattr(
        metering, "record_mock_usage",
        lambda **kw: recorded.append(kw) or {"recorded": True, **kw})
    _remove_dave(env)
    app = FastAPI()
    app.include_router(cost_metering_api.router)
    app.dependency_overrides[require_account_principal] = \
        lambda: _ctx("dave", ["dave"])
    client = TestClient(app, raise_server_exceptions=False)
    resp = client.post("/v1/cost/metering/mock-usage",
                       json={"bot_id": "bot-d", "tokens_in": 10})
    assert resp.status_code == 404
    assert recorded == []  # 零副作用
    resp = client.post("/v1/cost/metering/mock-usage",
                       json={"bot_id": "bot-d-legacy", "tokens_in": 10})
    assert resp.status_code == 201
    assert len(recorded) == 1
    # root 不限域
    app.dependency_overrides[require_account_principal] = \
        lambda: _ctx("boss", ["boss", "alice", "dave"], True)
    resp = client.post("/v1/cost/metering/mock-usage",
                       json={"bot_id": "bot-d", "tokens_in": 10})
    assert resp.status_code == 201
