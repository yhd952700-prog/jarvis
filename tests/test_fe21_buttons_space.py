"""fe21/buttons: anti-merge-loss re-audit + two true wirings.

Full audit of all 391 adapter keys (fe20's 389 + mcporg
listMcpPresets/installMcpPreset, both consumed) found no merge loss:
ops rows snapshot/load/handler all present, mcporg preset catalog
(load/snapshot/island cards/install handler) present, global22
memDecision ops row absent by intentional dedupe (fe19 memory-card
button is the single listMemoryDecisions consumer, pinned by
test_global22_frontend_consume).  Zero-external-call recount is 30,
matching the fe20 registry item for item.  Two real gaps wired into
existing p35 surfaces, no new top-level entry: getSupportTicket
(feedback-card ticket rows had close/status but no detail; support
router is human-gated at mount) and updateAccountSettings (account
card showed daily-digest/cost-routing read-only with no switch;
backend PUT /v1/a2a/settings is principal-scoped), plus fixing the
stale "timezone not auto-synced" copy.  Static guard pins the new
wiring and the mcporg/global22 single-consumption probes.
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
    monkeypatch.setenv("JARVIS_SUPPORT_TICKETS_FILE",
                       str(tmp_path / "support_tickets.json"))
    ops.set_ops_store(None)
    _reset_company_space_store()
    _reset_workbench_store()
    with TestClient(get_app(), raise_server_exceptions=False) as client:
        yield {"client": client}
    ops.set_ops_store(None)
    _reset_company_space_store()
    _reset_workbench_store()


def test_support_ticket_detail_human_gate(env):
    c = env["client"]
    r = c.post("/v1/support/feedback", headers=_auth("alice"),
               json={"subject": "详情探针", "body": "正文内容"})
    assert r.status_code == 201, r.text
    tid = r.json()["ticket"]["id"]
    # 无令牌：human 门拒绝，不泄露工单正文。
    r = c.get(f"/v1/support/tickets/{tid}")
    assert r.status_code in (401, 403), r.text
    assert "正文内容" not in r.text
    # 正对照：登录后可读详情；不存在工单中性 404。
    r = c.get(f"/v1/support/tickets/{tid}", headers=_auth("alice"))
    assert r.status_code == 200, r.text
    assert r.json()["ticket"]["body"] == "正文内容"
    r = c.get("/v1/support/tickets/nope", headers=_auth("alice"))
    assert r.status_code == 404, r.text


def test_account_settings_toggle_principal_scope(env):
    c = env["client"]
    # 无令牌拒绝。
    r = c.put("/v1/a2a/settings", json={"daily_digest_enabled": False})
    assert r.status_code in (401, 403), r.text
    # alice 关每日摘要/成本路由，只影响自己：bob/boss 仍为默认开。
    r = c.put("/v1/a2a/settings", headers=_auth("alice"),
              json={"daily_digest_enabled": False,
                    "cost_routing_enabled": False})
    assert r.status_code == 200, r.text
    assert r.json()["daily_digest_enabled"] is False
    assert r.json()["cost_routing_enabled"] is False
    for other in ("bob", "boss"):
        r = c.get("/v1/a2a/settings", headers=_auth(other))
        assert r.status_code == 200, r.text
        assert r.json()["daily_digest_enabled"] is True, other
        assert r.json()["cost_routing_enabled"] is True, other


def test_fe21_wiring_not_lost_in_merge():
    """防合并丢失守卫：两真接岛钮/宿主调用/handler 单定义 +
    mcporg 预设面与 global22 单消费探针在位。"""
    html = (ROOT / "ui2-clean" / "index.html").read_text(encoding="utf-8")
    author = html.split("/*__JARVIS_ISLANDS_START__*/")[0] + \
        html.split("/*__JARVIS_ISLANDS_END__*/", 1)[1]
    island = (ROOT / "frontend" / "src" / "workbench"
              / "settings-island.tsx").read_text(encoding="utf-8")
    skills = (ROOT / "frontend" / "src" / "workbench"
              / "skills-island.tsx").read_text(encoding="utf-8")
    for label in ("看详情", "每日摘要", "外部协作与成本路由"):
        assert label in island, label
    for call in ("A.getSupportTicket(id)", "A.updateAccountSettings("):
        assert author.count(call) == (1 if "getSupport" in call else 2), call
    for kind in ('kind==="tickets-detail"', 'kind==="digest-toggle"',
                 'kind==="cost-routing-toggle"'):
        assert author.count(kind) == 1, kind
    assert "本机选择尚未自动同步" not in author
    # mcporg 新面：预设单加载 + 安装 handler + 岛卡渲染。
    assert author.count("JarvisAdapter.listMcpPresets()") == 1
    assert author.count("JarvisAdapter.installMcpPreset(id)") == 1
    assert "onMcpPresetInstall" in skills and "presetsErr" in skills
    # global22 单消费：记忆决定钮在位、memDecision 重复面不复活。
    assert "记忆决定" in island
    assert "memDecision" not in island and "memDecision" not in author
    assert author.count("A.listMemoryDecisions(") == 1
