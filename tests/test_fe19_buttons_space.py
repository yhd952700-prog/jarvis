"""fe19/buttons: anti-merge-loss re-audit + three true wirings.

Full audit of all 389 adapter keys' host consumption found no new
merge-loss (ops rows snapshot/load/handler all present, fe18 guard
still pinned); the zero-external-call recount by true A/JarvisAdapter
calls is 37 (fe18's 36 plus pushUnsubscribe, previously miscounted
via the window.pushUnsubscribe host assignment -- it duplicates
unregisterPushSubscription).  Three real gaps wired into existing
surfaces, no new top-level entry: listEnterpriseDocuments
(enterprise KB row had counts + expiring list but no document list;
adapter now carries the current space_id, backend membership gate
404), identityPrincipals (identity ledger row had summary counts
only; backend human gate + account-scope convergence),
listMemoryDecisions (memory row copy claimed decisions wired but
nothing called it; adapter now carries the current space_id,
backend membership gate 404).  Static guard below pins the new
wiring single-definition so a future merge cannot silently drop it.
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
    monkeypatch.setenv("JARVIS_ACCOUNT_MEMORY_DB",
                       str(tmp_path / "account_memory.db"))
    ops.set_ops_store(None)
    _reset_company_space_store()
    _reset_workbench_store()
    store = get_company_space_store()
    a = store.create_company("公司A", "alice")
    with TestClient(get_app(), raise_server_exceptions=False) as client:
        yield {"client": client, "a": a["space_id"]}
    ops.set_ops_store(None)
    _reset_company_space_store()
    _reset_workbench_store()


def test_enterprise_documents_space_hint_membership_gate(env):
    c = env["client"]
    # bob 自报甲 Space：非成员中性 404，不作跨 Space 旁路。
    r = c.get("/v1/knowledge/enterprise/documents?limit=20&offset=0"
              f"&space_id={env['a']}", headers=_auth("bob"))
    assert r.status_code == 404, r.text
    r = c.get("/v1/knowledge/enterprise/documents?space_id=sp-nope",
              headers=_auth("alice"))
    assert r.status_code == 404, r.text
    # 正对照：alice 甲成员文档名单 200（documents+total）。
    r = c.get("/v1/knowledge/enterprise/documents?limit=20&offset=0"
              f"&space_id={env['a']}", headers=_auth("alice"))
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["documents"] == [] and body["total"] == 0


def test_identity_principals_account_scope(env):
    c = env["client"]
    # 无令牌：human 门拒绝。
    r = c.get("/v1/identity/principals")
    assert r.status_code in (401, 403), r.text
    # bob 账号作用域收敛：不见 alice 的人类主体。
    r = c.get("/v1/identity/principals", headers=_auth("bob"))
    assert r.status_code == 200, r.text
    humans = [p["principal"] for p in r.json()["principals"]
              if p["kind"] == "human"]
    assert "alice" not in humans, humans
    # 正对照：boss 根可见 alice。
    r = c.get("/v1/identity/principals", headers=_auth("boss"))
    assert r.status_code == 200, r.text
    humans = [p["principal"] for p in r.json()["principals"]
              if p["kind"] == "human"]
    assert "alice" in humans, humans


def test_memory_decisions_space_gate(env):
    c = env["client"]
    r = c.post("/v1/memory/decisions",
               json={"trigger": "甲公司报价时", "action": "守住甲底线",
                     "space_id": env["a"]},
               headers=_auth("alice"))
    assert r.status_code == 201, r.text
    # bob 自报甲 Space：非成员中性 404，决定内容不泄露。
    r = c.get(f"/v1/memory/decisions?space_id={env['a']}",
              headers=_auth("bob"))
    assert r.status_code == 404, r.text
    assert "守住甲底线" not in r.text
    r = c.get("/v1/memory/decisions?space_id=sp-nope",
              headers=_auth("alice"))
    assert r.status_code == 404, r.text
    # 正对照：alice 甲成员带当前空间可见决定。
    r = c.get(f"/v1/memory/decisions?space_id={env['a']}",
              headers=_auth("alice"))
    assert r.status_code == 200, r.text
    assert "守住甲底线" in r.text, r.text
    assert r.json()["scope"] == "space"


def test_fe19_wiring_not_lost_in_merge():
    """防合并丢失守卫：三真接岛钮/宿主调用/handler 单定义在位。"""
    html = (ROOT / "ui2-clean" / "index.html").read_text(encoding="utf-8")
    author = html.split("/*__JARVIS_ISLANDS_START__*/")[0] + \
        html.split("/*__JARVIS_ISLANDS_END__*/", 1)[1]
    # ci-i: settings host surface modularized to lazy asset.
    author += (ROOT / "ui2-clean" / "assets"
               / "host-settings.js").read_text(encoding="utf-8")
    island = (ROOT / "frontend" / "src" / "workbench"
              / "settings-island.tsx").read_text(encoding="utf-8")
    for row in ("看文档名单", "文档名单", "看身份名单", "身份名单",
                "记忆决定"):
        assert row in island, row
    for field in ("kbDocs", "identityDetail"):
        assert f"{field}:" in author, field
        assert field in island, field
    for call in ("A.listEnterpriseDocuments({limit:20,offset:0,"
                 "spaceId:curSpaceId()})",
                 "A.identityPrincipals()",
                 'A.listMemoryDecisions("",curSpaceId())'):
        assert author.count(call) == 1, call
    for kind in ('act==="kb-docs"', 'act==="identity-list"',
                 "memoryDecisions:async"):
        assert author.count(kind) == 1, kind
    # adapter 带 space_id 单通道
    assert '["space_id", opts.spaceId]' in author
    assert '["space_id", spaceId]]' in author
