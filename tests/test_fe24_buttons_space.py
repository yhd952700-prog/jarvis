"""fe24/buttons: anti-merge-loss re-audit + two true wirings.

Full audit vs fe23: adapter keys 394 -> 395 at baseline 79de371e
(v3d merge added ocrStatus, host-called; fe23 zero-call 24
item-for-item identical, no merge loss).  Two real gaps wired, no
new top-level entry, zero new CSS:
1. skillBindings: bindings surface only queried by employee
   (listSkillBindings); the per-skill endpoint
   GET /v1/skills/{id}/bindings (human gate, unknown skill 404)
   had no surface.  Wired into the existing p35f skill row,
   reusing the single bindings list.
2. avatarSnapshot: one-shot GET /v1/avatar-state/snapshot
   (account-subtree visibility, invisible = absent) had no
   surface; only the SSE stream was consumed.  Wired into the
   existing p35e settings surface, honest offline state kept.
Four exact-duplicate dead wrappers deleted (single channel kept):
skillLibraryCatalog (=skillLibrary), backupList
(=opsBackupList), createSupportTicket (same handler as
submitFeedback), adapter pushUnsubscribe
(=unregisterPushSubscription; host pushUnsubscribe() stays).
Keys 395 -> 391, zero-call 24 -> 18.
Static guard pins both wirings, the deletions, and fe23 probes.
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
    from src.company_space import (
        _reset_company_space_store, get_company_space_store)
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
    monkeypatch.setenv("JARVIS_WORKSPACE_ROOT", str(tmp_path / "ws"))
    monkeypatch.setenv("JARVIS_OPS_STATE", str(tmp_path / "ops_state.json"))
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


def test_skill_bindings_gate(env):
    c = env["client"]
    # 无令牌拒绝，不泄露绑定。
    r = c.get("/v1/skills/nope/bindings")
    assert r.status_code in (401, 403), r.text
    assert "bindings" not in r.text
    # 不存在的技能如实 404，不返回空表假装没绑定。
    r = c.get("/v1/skills/nope/bindings", headers=_auth("alice"))
    assert r.status_code == 404, r.text
    # 正对照：主人建技能后按技能查绑定，带 total/bindings。
    r = c.post("/v1/skills", headers=_auth("boss"),
               json={"name": "周报生成", "description": "把周报整理成要点"})
    assert r.status_code == 201, r.text
    skill_id = r.json()["id"]
    r = c.get(f"/v1/skills/{skill_id}/bindings", headers=_auth("alice"))
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["skill_id"] == skill_id
    assert body["total"] == len(body["bindings"])


def test_avatar_snapshot_gate(env):
    c = env["client"]
    # 无令牌拒绝，不泄露员工状态。
    r = c.get("/v1/avatar-state/snapshot")
    assert r.status_code in (401, 403), r.text
    assert "employees" not in r.text
    # 正对照：本人账号快照可读，带 employees/jarvis/seq。
    r = c.get("/v1/avatar-state/snapshot", headers=_auth("alice"))
    assert r.status_code == 200, r.text
    body = r.json()
    assert isinstance(body["employees"], list)
    assert "jarvis" in body and "seq" in body


def test_fe24_wiring_not_lost_in_merge():
    """防合并丢失守卫：两真接单定义 + 四死包装已删 + fe23 探针在位。"""
    html = (ROOT / "ui2-clean" / "index.html").read_text(encoding="utf-8")
    author = html.split("/*__JARVIS_ISLANDS_START__*/")[0] + \
        html.split("/*__JARVIS_ISLANDS_END__*/", 1)[1]
    island = (ROOT / "frontend" / "src" / "workbench"
              / "settings-island.tsx").read_text(encoding="utf-8")
    assert "查技能绑定" in island
    assert author.count("A.skillBindings(") == 1
    assert author.count('kind==="skill-bindings"') == 1
    assert "看状态快照" in island
    assert author.count("A.avatarSnapshot(") == 1
    assert author.count('kind==="avatar-snapshot"') == 1
    assert author.count("avatarStates:rows(L.avatarStates") == 1
    # 四个精确重复死包装整删，canonical 通道在位。
    # ci-cx: createSupportTicket 已由 first16 以差异化通道
    # 真接回 (POST /v1/support/tickets 建售后工单, 宿主
    # biz-ticket-create 真调用; submitFeedback 为
    # POST /v1/support/feedback, 非同端点别名)。钉单定义+
    # 单导出+单宿主调用, 防重复导出回潮 (first16 曾重复
    # 导出 listSupportTickets/closeSupportTicket, ci-cx 删重)。
    for dead in ("skillLibraryCatalog",):
        assert dead not in author, dead
    assert author.count("function createSupportTicket(") == 1
    assert author.count("createSupportTicket: createSupportTicket") == 1
    assert author.count("A.createSupportTicket(") == 1
    assert author.count("listSupportTickets: listSupportTickets") == 1
    assert author.count("closeSupportTicket: closeSupportTicket") == 1
    assert 'request("/v1/support/tickets", { method: "POST"' in author
    assert 'request("/v1/support/feedback"' in author
    assert "function backupList(" not in author
    assert "backupList: backupList" not in author
    assert "pushUnsubscribe: pushUnsubscribe" not in author
    assert "function skillLibrary(" in author
    assert "function opsBackupList(" in author
    assert "function submitFeedback(" in author
    assert "function unregisterPushSubscription(" in author
    # fe23 新面探针不回潮。
    assert author.count("A.usageByTask(") == 1
    assert author.count("JarvisAdapter.testConnection(id,") == 1
    assert "testProviderConn" not in author
