"""后端融合第二十二批分片 A：Space 负测（sync collect + 新面）。

1. 二十一批遗留：sync adapters collect 同步包被移出成员未门——
   collect/get 只认 owner 精确匹配，owner 本人被移出 Space 后仍能
   把甲 Space 的员工/任务/会话/知识全文打进同步包（祖先非成员
   owner 同病），conversations 还无条件 allow_legacy 暴露他人
   旧键会话，knowledge 无条件 include_unowned 带走无归属文档；
   put/delete/merge 写腿同病可改删甲 Space 实体。根修收敛
   space_guard 单权威（entity/agent_space_member_ok +
   principal_is_root），过滤/中性 None/零副作用，消失检测不把
   被过滤的存活实体误判删除传播墓碑；root/成员/legacy 不回退。
2. 新面（避十五至二十一批已修面）：support 工单无 reporter
   归属全集读写、voice turns 转写全文任一成员可读、cloud
   backup 快照清单 label/计数全集可见且任一成员可删他人快照、
   delegations 单查无 owner/Space 门。修法：reporter/exported_by
   归属过滤（legacy 无归属只给 root）、voice 诊断只给 root、
   delegation 按审批 owner 子树 + 员工 Space 门中性 not_found。
低敏登记：dispatch/status 纯全局计数 + running uuid 无名，
不修（见回报登记）。
真实 CompanySpaceStore/身份树/workbench/任务台账/会话库/HTTP，
knowledge 服务为边界替身（同 test_offline_sync_tasks 口径，
行形状含 space_id 与真实 list_documents 一致）。
"""
from __future__ import annotations

import json

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

import src.kernels.identity as identity_module
from src.ai.conversation_store import ConversationStore
from src.company_space import _reset_company_space_store, get_company_space_store
from src.gateway import a2b, cloud_backup, support_api, voice
from src.gateway.account_context import (
    AccountContext,
    require_account_principal,
    require_write_account_principal,
)
from src.gateway.decision_approval import create_decision_approval
from src.gateway.task_ledger import get_task_ledger, reset_task_ledger_instances
from src.kernels.identity import get_identity_manager
from src.knowledge.documents import scoped_document_id
from src.support import tickets as ticket_store
from src.sync.adapters import SyncAdapter
from src.voice import turns as voice_turns
from src.workbench.store import _reset_workbench_store, get_workbench_store

BOSS = ("boss", ("boss", "manager", "alice", "dave"))
MANAGER = ("manager", ("manager", "alice"))
ALICE = ("alice", ("alice",))
DAVE = ("dave", ("dave",))


class FakeKnowledge:
    """边界替身：行形状与真实 list_documents 一致（含 space_id），
    scope 过滤口径与 KnowledgeScope.covers 一致。"""

    def __init__(self, docs):
        self.docs = docs
        self.ingested = []
        self.deleted = []

    def list_documents(self, limit=200, offset=0, scope=None):
        rows = []
        for doc in self.docs:
            if scope is not None and not scope.covers(
                    doc.get("owner"), doc.get("space_id")):
                continue
            rows.append({k: doc[k] for k in
                         ("document_id", "title", "source", "space_id",
                          "updated_at")})
        return {"documents": rows[offset:offset + limit],
                "total": len(rows)}

    def document_chunks(self, document_id, scope=None):
        for doc in self.docs:
            if doc["document_id"] == document_id:
                return {"chunks": [{"text": doc["text"]}]}
        return {"chunks": []}

    def ingest(self, text, doc_id=None, metadata=None,
               owner_account_id=None):
        self.ingested.append((doc_id, text, owner_account_id))
        return {"deduplicated": False}

    def delete_document(self, document_id, scope=None):
        self.deleted.append(document_id)
        return {"deleted": True}


@pytest.fixture()
def env(tmp_path, monkeypatch):
    monkeypatch.setenv("JARVIS_COMPANY_SPACE_DB",
                       str(tmp_path / "company_space.db"))
    monkeypatch.setenv("JARVIS_DATA_DIR", str(tmp_path / "data"))
    monkeypatch.setenv("JARVIS_WORKSPACE_ROOT", str(tmp_path / "ws"))
    monkeypatch.setenv("JARVIS_WORKBENCH_DB", str(tmp_path / "wb.db"))
    monkeypatch.setenv("JARVIS_TASK_LEDGER_DB", str(tmp_path / "ledger.db"))
    monkeypatch.setenv("JARVIS_A2B_STATE_FILE", str(tmp_path / "a2b.json"))
    monkeypatch.setenv("JARVIS_WORKFLOW_DB", str(tmp_path / "workflow.db"))
    monkeypatch.setenv("JARVIS_WORKFLOW_SCHEDULER", "0")
    monkeypatch.setenv(ticket_store.TICKETS_ENV,
                       str(tmp_path / "tickets.json"))
    monkeypatch.setenv(cloud_backup.SNAPSHOT_DIR_ENV,
                       str(tmp_path / "cloud-backups"))
    monkeypatch.setattr(identity_module, "_global_manager", None)
    _reset_company_space_store()
    _reset_workbench_store()
    reset_task_ledger_instances()
    voice_turns.reset_turns()
    manager = get_identity_manager()
    manager.register_root_account("boss", permissions={"*"})
    manager.create_member_account(actor="boss", principal="manager",
                                  role="operator")
    manager.create_member_account(actor="manager", principal="alice",
                                  role="operator")
    manager.create_member_account(actor="boss", principal="dave",
                                  role="operator")
    store = get_company_space_store()
    company = store.create_company("公司A", owner="alice")
    space_id = company["space_id"]
    store.add_member(space_id, "dave", "member", actor="alice")
    wb = get_workbench_store()
    for bot_id, owner, name, bound in (
            ("bot-a", "alice", "甲公司机密员工", True),
            ("bot-d", "dave", "乙成员机密员工", True),
            ("bot-d-legacy", "dave", "乙无空间员工", False),
            ("bot-mgr", "manager", "经理名下甲员工", True),
            ("bot-boss", "boss", "主人名下甲员工", True)):
        fields = {"id": bot_id, "name": name, "job": "研究"}
        if bound:
            fields["space_id"] = space_id
            store.bind_bot(bot_id, company["company_id"])
        wb.create_bot(owner, fields)
    ledger = get_task_ledger()
    for task_id, owner, title, bound in (
            ("task-a", "alice", "甲公司机密任务", True),
            ("task-d", "dave", "乙成员机密任务", True),
            ("task-d-legacy", "dave", "乙无空间任务", False),
            ("task-mgr", "manager", "经理名下甲任务", True)):
        entry = {"goal_id": task_id, "state": "pending",
                 "natural_language": title, "owner_account_id": owner,
                 "created_at": 1000.0, "tasks": []}
        if bound:
            entry["space_id"] = space_id
        ledger.sync_goal(entry)
    conversations = ConversationStore(str(tmp_path / "conversations.db"))
    conversations.register_chat_session(
        "sess-d", owner_principal="dave", agent_id="bot-d",
        space_id=space_id)
    conversations.append("jarvis-dave-sess-d", 1, "user", "乙机密会话全文",
                         owner_principal="dave")
    conversations.append("jarvis-dave-sess-legacy", 1, "user",
                         "乙无空间会话", owner_principal="dave")
    conversations.append("jarvis-alice-sess-a", 1, "user", "甲机密会话全文",
                         owner_principal="alice")
    knowledge = FakeKnowledge([
        {"document_id": scoped_document_id("dave", "甲文档", space_id),
         "owner": "dave", "space_id": space_id, "title": "甲机密文档",
         "source": "sync", "text": "甲知识机密全文",
         "updated_at": "2026-12-19T00:00:00+00:00"},
        {"document_id": scoped_document_id("dave", "乙文档"),
         "owner": "dave", "space_id": "", "title": "乙无空间文档",
         "source": "sync", "text": "乙知识全文",
         "updated_at": "2026-12-19T00:00:00+00:00"},
        {"document_id": "unowned-doc", "owner": "", "space_id": "",
         "title": "无归属历史文档", "source": "legacy",
         "text": "无归属机密全文",
         "updated_at": "2026-12-19T00:00:00+00:00"},
    ])

    def adapter(owner):
        return SyncAdapter(owner, workbench=wb,
                           conversations=conversations,
                           knowledge_service=knowledge,
                           task_ledger=ledger)

    def ctx(viewer):
        node = manager.get_account(viewer[0])
        return AccountContext(principal=viewer[0], node=node,
                              subtree=tuple(viewer[1]), standalone=False)

    holder = {"viewer": BOSS}
    app = FastAPI()
    for router in (a2b.router, support_api.router, voice.router,
                   cloud_backup.owner_router):
        app.include_router(router)
    app.dependency_overrides[require_account_principal] = (
        lambda: ctx(holder["viewer"]))
    app.dependency_overrides[require_write_account_principal] = (
        lambda: ctx(holder["viewer"]))
    client = TestClient(app, raise_server_exceptions=False)
    yield {"holder": holder, "client": client, "ctx": ctx,
           "space_id": space_id, "store": store, "wb": wb,
           "ledger": ledger, "conversations": conversations,
           "knowledge": knowledge, "adapter": adapter, "tmp": tmp_path}
    _reset_company_space_store()
    _reset_workbench_store()
    reset_task_ledger_instances()
    voice_turns.reset_turns()
    monkeypatch.setattr(identity_module, "_global_manager", None)


def _as(env, viewer):
    env["holder"]["viewer"] = viewer


def _dump(body) -> str:
    return json.dumps(body, ensure_ascii=False)


def _live_ids(entities):
    return {e["id"] for e in entities if not e.get("deleted")}


def test_sync_collect_removed_member_and_ancestor_gated(env):
    # 成员时：dave 同步包含甲 Space 员工/任务/会话/知识。
    dave = env["adapter"]("dave")
    assert "bot-d" in _live_ids(dave.collect("workbench_bots"))
    assert "task-d" in _live_ids(dave.collect("tasks"))
    assert "甲知识机密全文" in _dump(dave.collect("knowledge_docs"))
    assert "乙机密会话全文" in _dump(dave.collect("conversations"))
    # 他人旧键会话不进 dave 的包（allow_legacy 只给 root）。
    assert "甲机密会话" not in _dump(dave.collect("conversations"))
    # 无归属历史文档不进成员的包。
    assert "无归属机密" not in _dump(dave.collect("knowledge_docs"))

    # 被移出后：四类只剩 legacy，机密名/全文不泄漏，get 中性 None，
    # 消失检测不把被过滤的存活实体误判删除（无墓碑）。
    assert env["store"].remove_member(env["space_id"], "dave",
                                       actor="alice")
    bots = dave.collect("workbench_bots")
    assert _live_ids(bots) == {"bot-d-legacy"}, bots
    assert "bot-d" not in {e["id"] for e in bots}, bots
    tasks = dave.collect("tasks")
    assert _live_ids(tasks) == {"task-d-legacy"}, tasks
    assert "task-d" not in {e["id"] for e in tasks}, tasks
    docs = dave.collect("knowledge_docs")
    assert "甲机密" not in _dump(docs) and "乙知识全文" in _dump(docs)
    convs = dave.collect("conversations")
    assert "乙机密会话" not in _dump(convs), convs
    assert "乙无空间会话" in _dump(convs), convs
    assert dave.get("workbench_bots", "bot-d") is None
    assert dave.get("tasks", "task-d") is None
    # 离线队列计数同步收窄（sync_status 腿）。
    from src.sync import service as sync_service
    status = sync_service.sync_status("dave")
    assert status["offline_queue"]["queued_total"] == 1, status

    # 祖先非成员 owner：名下甲 Space 员工/任务不进同步包。
    mgr = env["adapter"]("manager")
    assert "bot-mgr" not in _live_ids(mgr.collect("workbench_bots"))
    assert "task-mgr" not in _live_ids(mgr.collect("tasks"))
    assert mgr.get("workbench_bots", "bot-mgr") is None

    # 正对照：alice 成员、boss root 口径不变。
    alice = env["adapter"]("alice")
    assert "bot-a" in _live_ids(alice.collect("workbench_bots"))
    assert "task-a" in _live_ids(alice.collect("tasks"))
    boss = env["adapter"]("boss")
    assert "bot-boss" in _live_ids(boss.collect("workbench_bots"))


def test_sync_put_delete_merge_removed_member_zero_side_effect(env):
    assert env["store"].remove_member(env["space_id"], "dave",
                                       actor="alice")
    dave = env["adapter"]("dave")
    # put 改名甲 Space 员工/任务、delete 甲实体、merge 甲会话、
    # put 甲知识文档：一律零副作用。
    dave.put("workbench_bots", {"id": "bot-d", "updated_at": "",
                                "payload": {"name": "越权改名",
                                            "space_id": env["space_id"]}})
    assert env["wb"].get_bot(["dave"], "bot-d")["name"] == "乙成员机密员工"
    dave.put("tasks", {"id": "task-d", "updated_at": "",
                       "payload": {"title": "越权改名",
                                   "space_id": env["space_id"],
                                   "status": "pending"}})
    assert env["ledger"].get_task("task-d")["title"] == "乙成员机密任务"
    dave.delete("workbench_bots", "bot-d")
    assert env["wb"].get_bot(["dave"], "bot-d") is not None
    dave.delete("tasks", "task-d")
    assert env["ledger"].get_task("task-d") is not None
    outcome, _ = dave.merge_append_only("conversations", {
        "id": "jarvis-dave-sess-d",
        "payload": {"turns": [{"turn": 2, "role": "user",
                               "content": "越权续记"}]}})
    assert outcome == "kept"
    turns = env["conversations"].load_turns("jarvis-dave-sess-d")
    assert "越权续记" not in _dump(turns), turns
    space_doc_id = scoped_document_id("dave", "甲文档", env["space_id"])
    from src.gateway.data_portability import _strip_owner_prefix
    dave.put("knowledge_docs", {
        "id": _strip_owner_prefix(space_doc_id, "dave"), "updated_at": "",
        "payload": {"title": "越权", "text": "越权覆盖"}})
    assert env["knowledge"].ingested == []
    # 正对照：legacy 实体 put 仍可写。
    dave.put("workbench_bots", {"id": "bot-d-legacy", "updated_at": "",
                                "payload": {"name": "乙无空间员工改名"}})
    assert env["wb"].get_bot(
        ["dave"], "bot-d-legacy")["name"] == "乙无空间员工改名"


def test_support_tickets_and_voice_turns_owner_gated(env):
    c = env["client"]
    _as(env, ALICE)
    created = c.post("/v1/support/feedback", json={
        "subject": "甲机密工单", "body": "甲机密详情"})
    assert created.status_code == 201, created.text
    ticket_id = created.json()["ticket"]["id"]
    # 他人：列表/单查/改状态/关闭一律中性不可见零副作用。
    _as(env, DAVE)
    body = c.get("/v1/support/tickets").json()
    assert body["count"] == 0 and "甲机密" not in _dump(body), body
    assert c.get(f"/v1/support/tickets/{ticket_id}").status_code == 404
    assert c.patch(f"/v1/support/tickets/{ticket_id}/status",
                   json={"status": "closed"}).status_code == 404
    assert c.post(
        f"/v1/support/tickets/{ticket_id}/close").status_code == 404
    # 正对照：alice 本人、boss root 可读可改。
    for viewer in (ALICE, BOSS):
        _as(env, viewer)
        body = c.get("/v1/support/tickets").json()
        assert "甲机密工单" in _dump(body), body
    _as(env, ALICE)
    moved = c.patch(f"/v1/support/tickets/{ticket_id}/status",
                    json={"status": "in_progress"})
    assert moved.status_code == 200, moved.text

    turn = voice_turns.start_turn("sess-a")
    voice_turns.finish_turn(turn["turn_id"], transcript="甲语音机密转写")
    _as(env, DAVE)
    body = c.get("/v1/voice/turns",
                 params={"conversation_id": "sess-a"}).json()
    assert body["count"] == 0 and "甲语音机密" not in _dump(body), body
    _as(env, BOSS)
    body = c.get("/v1/voice/turns",
                 params={"conversation_id": "sess-a"}).json()
    assert "甲语音机密转写" in _dump(body), body


def _write_snapshot(env, snapshot_id, exported_by, label):
    directory = env["tmp"] / "cloud-backups"
    directory.mkdir(parents=True, exist_ok=True)
    meta = {"format": cloud_backup.SNAPSHOT_META_FORMAT,
            "snapshot_id": snapshot_id,
            "created_at": "2026-12-19T00:00:00+00:00",
            "label": label, "scope": "self", "exported_by": exported_by,
            "members": 1, "files": 1, "bytes": 1, "bundle_bytes": 1}
    (directory / f"{snapshot_id}.meta.json").write_text(
        json.dumps(meta), encoding="utf-8")
    (directory / f"{snapshot_id}.bundle.json").write_text(
        "{}", encoding="utf-8")


def test_cloud_backup_list_delete_and_delegation_owner_gated(env):
    c = env["client"]
    _write_snapshot(env, "snap-20261219T000000Z-aaaaaa", "alice",
                    "甲机密快照标签")
    _write_snapshot(env, "snap-20261219T010000Z-bbbbbb", "dave",
                    "乙快照标签")
    # 他人快照 label/计数不进清单，删除中性拒绝零副作用。
    _as(env, DAVE)
    body = c.get("/v1/owner/cloud-backup").json()
    assert "甲机密快照" not in _dump(body), body
    assert body["count"] == 1, body
    assert [s["label"] for s in body["snapshots"]] == ["乙快照标签"], body
    # HTTP delete route was retired with the old accounts API;
    # the owner gate lives in delete_snapshot itself.
    import pytest as _pytest
    with _pytest.raises(Exception) as _exc:
        cloud_backup.delete_snapshot(
            actor="dave",
            snapshot_id="snap-20261219T000000Z-aaaaaa")
    assert getattr(_exc.value, "status_code", None) == 404
    assert (env["tmp"] / "cloud-backups" /
            "snap-20261219T000000Z-aaaaaa.meta.json").exists()
    # 正对照：alice 本人、boss root 见自己的/全部。
    _as(env, ALICE)
    body = c.get("/v1/owner/cloud-backup").json()
    assert [s["label"] for s in body["snapshots"]] == ["甲机密快照标签"]
    _as(env, BOSS)
    body = c.get("/v1/owner/cloud-backup").json()
    assert body["count"] == 2, body

    # delegations 单查：甲审批状态不给祖先非成员/他人。
    created = create_decision_approval(
        title="Bot 分派子任务：甲机密分派", operation="team.subtask",
        reason="甲机密原因", submitted_by="alice",
        owner_account_id="alice",
        extra_inputs={"from_bot": "bot-a", "to_bot": "bot-d",
                      "subtask_title": "甲机密分派"})
    state = a2b.load_state()
    state.setdefault("delegations", []).append({
        "delegation_id": "del-a", "from_bot": "bot-a", "to_bot": "bot-d",
        "title": "甲机密分派", "approval_id": created["approval_id"],
        "status": "pending_approval"})
    a2b.save_state(state)
    for viewer in (MANAGER, DAVE):
        _as(env, viewer)
        body = a2b.delegation_status(created["approval_id"],
                                     viewer=env["ctx"](viewer))
        assert body["status"] == "not_found", body
    for viewer in (ALICE, BOSS):
        _as(env, viewer)
        body = a2b.delegation_status(created["approval_id"],
                                     viewer=env["ctx"](viewer))
        assert body["status"] == "pending", body
