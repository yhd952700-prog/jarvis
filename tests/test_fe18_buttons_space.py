"""fe18/buttons: anti-merge-loss host audit + three true wirings.

Full audit of all 389 adapter keys' host consumption found no new
merge-loss (ops rows inbox/kb/ledger/skillRun snapshot+load+handler
all present); the 39 zero-external-call keys were re-reviewed and
three real gaps wired into existing surfaces, no new top-level
entry: expiringEnterpriseDocuments (enterprise KB row, adapter now
carries the current space_id, backend membership gate 404),
toolWhitelist (governance tool row had grant/revoke but no list,
owner gate 403), routinesSummary (routines row, backend
Space-filtered summary).  Static guard below pins the ops-row
snapshot/load/handler wiring so a future merge cannot silently
drop it again (fe17 global15/16 lesson).
"""
from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from src.gateway.main import get_app
from src.security.jwt_handler import create_access_token

ROOT = Path(__file__).resolve().parents[1]


def _auth(subject: str) -> dict:
    token, _ = create_access_token(
        subject, roles=["admin"], ttl=600,
        metadata={"kind": "human", "scope": "L0"})
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture()
def env(tmp_path, monkeypatch):
    from src.ai import ops_console as ops
    from src.company_space import _reset_company_space_store, get_company_space_store
    from src.kernels.identity import get_identity_manager
    from src.tasks.routines import reset_routine_store
    from src.workbench.store import _reset_workbench_store

    manager = get_identity_manager()
    manager.register_root_account("boss", permissions={"*"})
    for name in ("alice", "bob"):
        manager.register_self_service_account(name)
    monkeypatch.setenv("JARVIS_COMPANY_SPACE_DB",
                       str(tmp_path / "company_space.db"))
    monkeypatch.setenv("JARVIS_WORKBENCH_DB", str(tmp_path / "workbench.db"))
    monkeypatch.setenv("CONVERSATION_DB_PATH", str(tmp_path / "conv.db"))
    monkeypatch.setenv("JARVIS_DATA_DIR", str(tmp_path / "data"))
    monkeypatch.setenv("JARVIS_OPS_STATE", str(tmp_path / "ops_state.json"))
    monkeypatch.setenv("JARVIS_KNOWLEDGE_ENTERPRISE_DB",
                       str(tmp_path / "kb.sqlite3"))
    monkeypatch.setenv("JARVIS_ROUTINES_DB", str(tmp_path / "routines.db"))
    ops.set_ops_store(None)
    _reset_company_space_store()
    _reset_workbench_store()
    reset_routine_store()
    store = get_company_space_store()
    a = store.create_company("公司A", "alice")
    with TestClient(get_app(), raise_server_exceptions=False) as client:
        yield {"client": client, "a": a["space_id"]}
    ops.set_ops_store(None)
    reset_routine_store()
    _reset_company_space_store()
    _reset_workbench_store()


def test_expiring_documents_space_hint_membership_gate(env):
    c = env["client"]
    # bob 自报甲 Space：非成员中性 404，不作跨 Space 旁路。
    r = c.get("/v1/knowledge/enterprise/expiring?days=30&limit=20"
              f"&space_id={env['a']}", headers=_auth("bob"))
    assert r.status_code == 404, r.text
    r = c.get("/v1/knowledge/enterprise/expiring?space_id=sp-nope",
              headers=_auth("alice"))
    assert r.status_code == 404, r.text
    # 正对照：alice 甲成员临期名单 200（计数+文档表）。
    r = c.get("/v1/knowledge/enterprise/expiring?days=30&limit=20"
              f"&space_id={env['a']}", headers=_auth("alice"))
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["counts"] == {"expired": 0, "expiring": 0}
    assert body["documents"] == [] and body["total"] == 0


def test_tool_whitelist_list_owner_gate(env):
    c = env["client"]
    # alice 非 owner：查名单 403 零副作用。
    r = c.get("/v1/governance/tool-whitelist/bot-a", headers=_auth("alice"))
    assert r.status_code == 403, r.text
    # 正对照：boss owner 查名单 200，默认策略明示。
    r = c.get("/v1/governance/tool-whitelist/bot-a", headers=_auth("boss"))
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["bot_key"] == "bot-a" and "tools" in body
    assert "explicit" in body and "policy" in body


def test_routines_summary_space_filtered(env):
    from src.tasks.routines import get_routine_store

    store = get_routine_store()
    store.create_routine(
        name="甲公司例程", owner_account_id="alice", created_by="alice",
        trigger_type="schedule", schedule="0 8 * * *",
        timezone_name="America/Tijuana", action_kind="chat_message",
        action_text="甲公司汇报", plan_title="", plan_goal="",
        plan_steps=[], webhook_secret="", agent_bot="bot-a",
        space_id=env["a"])
    c = env["client"]
    # bob 非甲成员且非 owner 子树：汇总不得计甲例程。
    r = c.get("/v1/routines/summary", headers=_auth("bob"))
    assert r.status_code == 200, r.text
    assert r.json()["total"] == 0, r.text
    assert "甲公司" not in r.text
    # 正对照：alice 甲成员汇总计入。
    r = c.get("/v1/routines/summary", headers=_auth("alice"))
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["total"] == 1 and body["enabled"] == 1, body
    for key in ("auto_paused", "failed_24h", "paused_all"):
        assert key in body, body


def test_ops_rows_host_wiring_not_lost_in_merge():
    """防合并丢失守卫：ops 行快照字段/加载调用/handler 单定义在位。"""
    html = (ROOT / "ui2-clean" / "index.html").read_text(encoding="utf-8") + (ROOT / "ui2-clean" / "assets" / "host-settings.js").read_text(encoding="utf-8")  # host-modular 设置懒 chunk 同为宿主源
    author = html.split("/*__JARVIS_ISLANDS_START__*/")[0] + \
        html.split("/*__JARVIS_ISLANDS_END__*/", 1)[1]
    island = (ROOT / "frontend" / "src" / "workbench"
              / "settings-island.tsx").read_text(encoding="utf-8")
    # 岛面行与快照字段
    for row in ("操作台待办", "企业知识库", "操作台账本", "技能运行",
                "操作台舰队", "操作台日报", "看临期文档", "查工具名单",
                "例行运行"):
        assert row in island, row
    for field in ("inbox", "kb", "kbDetail", "ledger", "skillRun",
                  "fleet", "daily"):
        assert f"{field}:" in author, field
        assert field in island, field
    # 宿主加载单通道（adapter 键真调用）
    for call in ("A.opsInbox()", "A.knowledgeEnterpriseStatus(curSpaceId())",
                 "A.opsLedgerDrilldown()", "A.skillLibraryUsage()",
                 "A.expiringEnterpriseDocuments(30,20,curSpaceId())",
                 "A.toolWhitelist(bot)", "A.routinesSummary()",
                 "A.setOpsBalanceAlert(prov,body)"):
        assert author.count(call) == 1, call
    # handler kind 在位且单定义
    for kind in ('act==="kb-expiring"', 'kind==="gov-tool-list"',
                 'kind==="ops-balance"'):
        assert author.count(kind) == 1, kind
    for fn in ("function opsInboxView()", "function opsKbView()",
               "function opsLedgerView()", "function opsSkillRunView()",
               "function opsSnapshot()", "function opsLoad()",
               "function opsAction(act,id)"):
        assert author.count(fn) == 1, fn
