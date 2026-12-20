"""fe17/buttons: restored ops inbox / enterprise KB status / balance
alert host wiring + skill library categories/usage.

Deep check found global15/c (opsInbox, setOpsBalanceAlert) and
global16/c (knowledgeEnterpriseStatus) island surfaces merged but
their host wiring lost in a later merge (snapshot fields never
supplied, ops-balance action had no handler). This batch restores
the single-adapter host channel and wires skillLibraryCategories /
skillLibraryUsage into the existing skills page. Gates are the
backend's own: ops inbox/balance are owner-only (root guard, lock
423), enterprise status validates the space hint membership
(non-member neutral 404), skill library faces require a human
principal.
"""
from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from src.gateway.main import get_app
from src.security.jwt_handler import create_access_token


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
    monkeypatch.setenv("JARVIS_KNOWLEDGE_ENTERPRISE_DB", str(tmp_path / "kb.sqlite3"))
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


def test_ops_inbox_and_balance_owner_gate(env):
    c = env["client"]
    # alice 非 owner：待办与余额告警均 403，零副作用。
    r = c.get("/v1/ops/inbox", headers=_auth("alice"))
    assert r.status_code == 403, r.text
    r = c.put("/v1/ops/balance-alerts/openai",
              json={"spend_cap": 10, "alert_ratio": 0.5},
              headers=_auth("alice"))
    assert r.status_code == 403, r.text
    # 正对照：boss owner 待办 200 只读计数，余额告警写入成功。
    r = c.get("/v1/ops/inbox", headers=_auth("boss"))
    assert r.status_code == 200, r.text
    assert r.json()["read_only"] is True
    r = c.put("/v1/ops/balance-alerts/openai",
              json={"spend_cap": 10, "alert_ratio": 0.5},
              headers=_auth("boss"))
    assert r.status_code == 200, r.text
    assert r.json()["spend_cap"] == 10


def test_enterprise_status_space_hint_membership_gate(env):
    c = env["client"]
    # bob 自报甲 Space：非成员中性 404，不作跨 Space 旁路。
    r = c.get(f"/v1/knowledge/enterprise/status?space_id={env['a']}",
              headers=_auth("bob"))
    assert r.status_code == 404, r.text
    r = c.get("/v1/knowledge/enterprise/status?space_id=sp-nope",
              headers=_auth("alice"))
    assert r.status_code == 404, r.text
    # 正对照：alice 甲成员状态计数 200。
    r = c.get(f"/v1/knowledge/enterprise/status?space_id={env['a']}",
              headers=_auth("alice"))
    assert r.status_code == 200, r.text
    body = r.json()
    for key in ("documents", "chunks", "categories", "expired", "expiring"):
        assert key in body, body


def test_skill_library_categories_usage_require_human(env):
    c = env["client"]
    for path in ("/v1/skills/library/categories",
                 "/v1/skills/library/usage"):
        r = c.get(path)
        assert r.status_code in (401, 403), (path, r.text)
        r = c.get(path, headers=_auth("alice"))
        assert r.status_code == 200, (path, r.text)
    assert "categories" in c.get(
        "/v1/skills/library/categories", headers=_auth("alice")).json()
    usage = c.get("/v1/skills/library/usage",
                  headers=_auth("alice")).json()
    assert "total_runs_started" in usage and "skills" in usage
