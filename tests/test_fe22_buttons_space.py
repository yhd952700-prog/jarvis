"""fe22/buttons: anti-merge-loss re-audit + two true wirings.

Full audit of all 391 adapter keys found no merge loss vs fe21
(host true calls 363, zero-call 28 item-for-item; ops rows 31 +
21 btn acts + snapshot fields 74/74 + p35 triples 90 kinds all
present; fe21 getSupportTicket/updateAccountSettings probes and
mcporg/global22 single-consumption all present).  Two real gaps
wired into the existing p35e settings surface, no new top-level
entry: evaluatePermission (permission surface had no read-only
trial; backend require_agent_read, members only own bots,
create_request=False never creates an approval request) and
checkMemberEmail (no member-email check surface; backend
visible-company gate, typo/domain advice never blocks).  Static
guard pins the new wiring and the fe21 probes.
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
    from src.company_space import _reset_company_space_store
    from src.gateway import permission_center_api as perm_api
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
    monkeypatch.setenv("JARVIS_PERMISSION_CENTER_DB",
                       str(tmp_path / "perm.db"))
    ops.set_ops_store(None)
    perm_api._service = None
    _reset_company_space_store()
    _reset_workbench_store()
    with TestClient(get_app(), raise_server_exceptions=False) as client:
        yield {"client": client}
    ops.set_ops_store(None)
    perm_api._service = None
    _reset_company_space_store()
    _reset_workbench_store()


def _company_and_bot(c, who="alice"):
    r = c.post("/v1/companies", headers=_auth(who),
               json={"name": f"{who}的空间"})
    assert r.status_code == 201, r.text
    company = r.json()["company"]
    r = c.post("/v1/workbench/bots", headers=_auth(who),
               json={"name": "员工甲",
                     "company_id": company["company_id"]})
    assert r.status_code == 201, r.text
    return company, r.json()["bot"]


def test_permission_evaluate_member_gate(env):
    c = env["client"]
    _company, bot = _company_and_bot(c, "alice")
    body = {"agent_id": bot["id"], "category": "filesystem",
            "action": "read", "create_request": False}
    # 无令牌：human 门拒绝，不泄露判定。
    r = c.post("/api/v2/permissions/evaluate", json=body)
    assert r.status_code in (401, 403), r.text
    assert "capability_state" not in r.text
    # 跨账号：bob 试算 alice 的员工中性 404，不泄露存在性。
    r = c.post("/api/v2/permissions/evaluate", headers=_auth("bob"),
               json=body)
    assert r.status_code == 404, r.text
    assert "capability_state" not in r.text
    # 正对照：本人可只读试算，且不建审批单。
    r = c.post("/api/v2/permissions/evaluate", headers=_auth("alice"),
               json=body)
    assert r.status_code == 200, r.text
    assert "allowed" in r.json() and "capability_state" in r.json()
    assert not r.json().get("approval_request")


def test_member_email_check_company_gate(env):
    c = env["client"]
    company, _bot = _company_and_bot(c, "alice")
    cid = company["company_id"]
    body = {"email": "member@gmial.com",
            "allowed_domains": ["example.com"]}
    # 无令牌拒绝。
    r = c.post(f"/v1/companies/{cid}/member-email/check", json=body)
    assert r.status_code in (401, 403), r.text
    # 跨账号/Space：bob 看不见 alice 的公司，中性 404 不泄露。
    r = c.post(f"/v1/companies/{cid}/member-email/check",
               headers=_auth("bob"), json=body)
    assert r.status_code == 404, r.text
    assert "gmial" not in r.text
    # 正对照：本人可查，只建议不阻断（200）。
    r = c.post(f"/v1/companies/{cid}/member-email/check",
               headers=_auth("alice"), json=body)
    assert r.status_code == 200, r.text
    assert r.json()["company_id"] == cid


def test_fe22_wiring_not_lost_in_merge():
    """防合并丢失守卫：两真接岛钮/宿主调用/handler 单定义 +
    fe21 新面探针在位。"""
    html = (ROOT / "ui2-clean" / "index.html").read_text(encoding="utf-8")
    author = html.split("/*__JARVIS_ISLANDS_START__*/")[0] + \
        html.split("/*__JARVIS_ISLANDS_END__*/", 1)[1]
    island = (ROOT / "frontend" / "src" / "workbench"
              / "settings-island.tsx").read_text(encoding="utf-8")
    for label in ("试算权限", "检查邮箱"):
        assert label in island, label
    assert author.count("A.evaluatePermission(") == 1
    assert author.count("A.checkMemberEmail(") == 1
    for kind in ('kind==="perm-evaluate"',
                 'kind==="member-email-check"'):
        assert author.count(kind) == 1, kind
    # fe21 新面探针：工单详情 + 账号开关单定义在位。
    assert author.count("A.getSupportTicket(id)") == 1
    assert author.count("A.updateAccountSettings(") == 2
    for label in ("看详情", "每日摘要开关", "成本路由开关"):
        assert label in island, label
    # mcporg/global22 单消费不回潮。
    assert author.count("JarvisAdapter.listMcpPresets()") == 1
    assert author.count("A.listMemoryDecisions(") == 1
    assert "memDecision" not in author
