"""fe16/buttons: reminder edit / three-library search / skill audit.

Backend contracts existed with zero frontend entry (adapter
updateReminder / searchAllFiles / skillAudit were zero-call); this
batch wires them into the existing reminder card, file card and
skill detail modal through the single adapter channel. The Space
gates are the backend's own: space-bound reminders are neutral-404
for non-members on PATCH (zero side effects), search-all validates
the space hint membership (non-member 404, never a cross-Space
bypass), skill audit requires a human principal.
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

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
    from src.company_space import _reset_company_space_store, get_company_space_store
    from src.kernels.identity import get_identity_manager
    from src.workbench.store import _reset_workbench_store

    manager = get_identity_manager()
    manager.register_root_account("boss", permissions={"*"})
    for name in ("alice", "bob", "dave"):
        manager.register_self_service_account(name)
    monkeypatch.setenv("JARVIS_COMPANY_SPACE_DB",
                       str(tmp_path / "company_space.db"))
    monkeypatch.setenv("JARVIS_WORKBENCH_DB", str(tmp_path / "workbench.db"))
    monkeypatch.setenv("CONVERSATION_DB_PATH", str(tmp_path / "conv.db"))
    monkeypatch.setenv("JARVIS_DATA_DIR", str(tmp_path / "data"))
    monkeypatch.setenv("JARVIS_REMINDERS_DB", str(tmp_path / "reminders.db"))
    _reset_company_space_store()
    _reset_workbench_store()
    store = get_company_space_store()
    a = store.create_company("公司A", "alice")
    b = store.create_company("公司B", "bob")
    with TestClient(get_app(), raise_server_exceptions=False) as client:
        yield {"client": client, "a": a["space_id"], "b": b["space_id"],
               "store": store}
    _reset_company_space_store()
    _reset_workbench_store()


def test_reminder_edit_text_own_space_and_cross_space_404(env):
    from src.tasks.reminders import get_reminder_service

    service = get_reminder_service()
    # ci-cx: 硬编码 2026-12-25 到期后成过去时间 (CI run
    # 51760232528 shard6 红)。动态未来时间, 不再写死日期。
    future = (datetime.now(timezone.utc) + timedelta(days=30)).strftime(
        "%Y-%m-%dT%H:%M")
    created = service.create_explicit(
        "alice", title="甲提醒", run_at_local=future,
        repeat="once", space_id=env["a"])
    rid = created["id"] if "id" in created else created["reminder_id"]
    c = env["client"]
    # bob 非甲成员：自然语言编辑中性 404，零副作用。
    r = c.patch(f"/v1/reminders/{rid}",
                json={"text": "明天下午4点提醒我开会"},
                headers=_auth("bob"))
    assert r.status_code == 404, r.text
    record = service.store.get(rid, user_id="alice")
    assert record and record["title"] == "甲提醒", record
    # 正对照：alice 本人同 Space 编辑成功（表单式改标题）。
    r = c.patch(f"/v1/reminders/{rid}", json={"title": "甲提醒改名"},
                headers=_auth("alice"))
    assert r.status_code == 200, r.text
    record = service.store.get(rid, user_id="alice")
    assert record and record["title"] == "甲提醒改名", record


def test_search_all_space_hint_membership_gate(env):
    c = env["client"]
    # bob 自报甲 Space：非成员 404，不作跨 Space 旁路。
    r = c.get(f"/v1/files/search-all?q=报告&space_id={env['a']}",
              headers=_auth("bob"))
    assert r.status_code == 404, r.text
    r = c.get("/v1/files/search-all?q=报告&space_id=sp-nope",
              headers=_auth("alice"))
    assert r.status_code == 404, r.text
    # 正对照：alice 甲成员三库搜索 200，逐库 sources 如实汇报。
    r = c.get(f"/v1/files/search-all?q=报告&space_id={env['a']}",
              headers=_auth("alice"))
    assert r.status_code == 200, r.text
    sources = r.json().get("sources") or []
    assert {s["key"] for s in sources} >= {"workspace"}, sources


def test_skill_audit_requires_human_principal(env):
    c = env["client"]
    r = c.get("/v1/skills/nope-skill/audit")
    assert r.status_code in (401, 403), r.text
    r = c.get("/v1/skills/nope-skill/audit", headers=_auth("alice"))
    assert r.status_code == 200, r.text
    assert r.json()["events"] == []
