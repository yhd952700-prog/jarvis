"""Core-fusion shard A negative/pre-check tests (2026-12-19).

Written before the replacement: OpenMausBot BotCreationDraft staging
core (patch/consent separation/export), admin_scope latch safety
(TTL, per-gateway key, no duplicate request), layout/admin default ON.
"""
from __future__ import annotations

import asyncio

import pytest
from fastapi.testclient import TestClient

PASSWORD = "corefusion-test-pass"


@pytest.fixture
def client(tmp_path, monkeypatch):
    vals = {
        "JARVIS_HUMAN_IDENTITIES_BACKEND": "file",
        "JARVIS_HUMAN_IDENTITIES_FILE": str(tmp_path / "identities.json"),
        "JARVIS_HUMAN_IDENTITIES_INTEGRITY_KEY": "corefusion-test-key",
        "JARVIS_AUTH_SECRETS_FILE": str(tmp_path / "auth_secrets.json"),
        "JARVIS_WORKBENCH_DB": str(tmp_path / "workbench.db"),
        "JARVIS_COMPANY_SPACE_DB": str(tmp_path / "company_space.db"),
        "JARVIS_DATA_DIR": str(tmp_path / "data"),
    }
    for k, v in vals.items():
        monkeypatch.setenv(k, v)
    for env in ("JARVIS_OPENMAUSBOT_CREATION_DRAFT_ENABLED",
                "JARVIS_RAKAZO_LAYOUT_ENABLED",
                "JARVIS_OPENMAUSBOT_ADMIN_SCOPE_ENABLED"):
        monkeypatch.delenv(env, raising=False)
    import src.gateway.workbench as wb
    import src.kernels.identity as identity
    from src.company_space import _reset_company_space_store
    from src.workbench.store import _reset_workbench_store
    monkeypatch.setattr(identity, "_global_manager", None)
    _reset_workbench_store(); _reset_company_space_store()
    with wb._creation_drafts_lock:
        wb._creation_drafts.clear()
    from src.gateway.main import get_app
    with TestClient(get_app()) as c:
        yield c
    with wb._creation_drafts_lock:
        wb._creation_drafts.clear()
    _reset_workbench_store(); _reset_company_space_store()


def _auth(client, principal="boss"):
    r = client.post("/v1/accounts/register",
                    json={"principal": principal, "password": PASSWORD})
    assert r.status_code == 200, r.text
    r = client.post("/v1/auth/login",
                    json={"principal": principal, "secret": PASSWORD})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


def _draft(client, h, **kw):
    payload = {"sentence": "整理询盘", "name": "助理"}
    payload.update(kw)
    r = client.post("/v1/workbench/bots/creation-drafts", json=payload, headers=h)
    assert r.status_code == 201, r.text
    return r.json()["draft"]


# --- BotCreationDraft staging core ----------------------------------- #
def test_patch_draft_then_confirm_uses_patched_profile(client):
    h = _auth(client)
    d = _draft(client, h)
    r = client.patch(f"/v1/workbench/bots/creation-drafts/{d['draft_id']}",
                     json={"name": "新名字", "sentence": "做报表",
                           "advanced": {"department": "运营"}}, headers=h)
    assert r.status_code == 200, r.text
    view = r.json()["draft"]
    assert view["name"] == "新名字" and view["sentence"] == "做报表"
    assert view["advanced"]["department"] == "运营"
    assert view["employee_id"] is None
    r = client.post(f"/v1/workbench/bots/creation-drafts/{d['draft_id']}/confirm",
                    headers=h)
    assert r.status_code == 201, r.text
    assert r.json()["bot"]["name"] == "新名字"
    assert r.json()["bot"]["department"] == "运营"


def test_patch_rejects_space_owner_secret_autoapprove_and_unappliable(client):
    h = _auth(client)
    d = _draft(client, h)
    url = f"/v1/workbench/bots/creation-drafts/{d['draft_id']}"
    for body in ({"space_id": "sp-1"}, {"company_id": "co-1"},
                 {"owner": "other"}, {"advanced": {"api_key": "sk-x"}},
                 {"advanced": {"department": {"token": "x"}}},
                 {"autoApprove": True},
                 {"routines": [{"name": "r"}]}, {"skills": [{"name": "s"}]},
                 {"memory": {"k": 123}}, {"avatar_id": "jarvis-family-00"}):
        r = client.patch(url, json=body, headers=h)
        assert r.status_code == 422, (body, r.text)
    # 草稿未被任何拒绝的 patch 改动
    r = client.post(f"{url}/confirm", headers=h)
    assert r.status_code == 201, r.text
    assert r.json()["bot"]["name"] == "助理"


def test_consent_separate_from_profile_and_not_in_bot(client):
    from src.integrations.openmausbot.creation_draft import (
        create_creation_draft, patch_creation_draft)
    draft = create_creation_draft("做事", name="甲")
    patch_creation_draft(draft, {"acknowledgeLocalAuto": True,
                                 "acknowledgePeerScope": False,
                                 "department": "运营"})
    assert draft.consent == {"acknowledgeLocalAuto": True,
                             "acknowledgePeerScope": False}
    exported = draft.export()
    assert "acknowledgeLocalAuto" not in exported["profile"]
    assert exported["profile"]["department"] == "运营"
    assert exported["memory"] == {} and exported["skills"] == []
    assert exported["routines"] == []
    exported["profile"]["department"] = "改"
    assert draft.export()["profile"]["department"] == "运营"  # 深拷贝


def test_advanced_deep_copied_from_caller():
    from src.integrations.openmausbot.creation_draft import create_creation_draft
    advanced = {"department": "运营"}
    draft = create_creation_draft("做事", advanced=advanced)
    advanced["department"] = "被外部改"
    assert draft.advanced["department"] == "运营"
    view_advanced = draft.advanced
    view_advanced["department"] = "视图改"
    assert draft.advanced["department"] == "运营"


def test_patch_other_owner_404(client):
    h = _auth(client)
    d = _draft(client, h)
    # 第二个 root 账号不可行时用子账号 manager（同既有 owner 隔离测法）
    created = client.post("/v1/accounts",
                          json={"principal": "peer", "role": "manager"}, headers=h)
    assert created.status_code == 200, created.text
    act = client.post("/v1/accounts/activate", json={
        "principal": "peer", "code": created.json()["activation_code"],
        "password": PASSWORD})
    assert act.status_code == 200, act.text
    login = client.post("/v1/auth/login",
                        json={"principal": "peer", "secret": PASSWORD})
    peer = {"Authorization": f"Bearer {login.json()['access_token']}"}
    r = client.patch(f"/v1/workbench/bots/creation-drafts/{d['draft_id']}",
                     json={"name": "偷改"}, headers=peer)
    assert r.status_code == 404, r.text


# --- layout / admin default ON --------------------------------------- #
def test_layout_default_on_and_explicit_off(client, monkeypatch):
    h = _auth(client)
    r = client.get("/v1/workbench/layout-config",
                   params={"viewport_width": 390}, headers=h)
    assert r.status_code == 200 and r.json()["enabled"] is True, r.text
    assert r.json()["layout"]["mode"] == "mobile"
    monkeypatch.setenv("JARVIS_RAKAZO_LAYOUT_ENABLED", "0")
    r = client.get("/v1/workbench/layout-config", headers=h)
    assert r.json()["enabled"] is False and r.json()["config"] is None
    monkeypatch.setenv("JARVIS_RAKAZO_LAYOUT_ENABLED", "garbage")
    r = client.get("/v1/workbench/layout-config", headers=h)
    assert r.json()["enabled"] is False  # 垃圾值不误开


def test_admin_scope_default_on_ttl_and_bounded(monkeypatch):
    from src.integrations.openmausbot import admin_scope
    monkeypatch.delenv("JARVIS_OPENMAUSBOT_ADMIN_SCOPE_ENABLED", raising=False)
    assert admin_scope.admin_scope_enabled() is True
    monkeypatch.setenv("JARVIS_OPENMAUSBOT_ADMIN_SCOPE_ENABLED", "garbage")
    assert admin_scope.admin_scope_enabled() is False
    monkeypatch.delenv("JARVIS_OPENMAUSBOT_ADMIN_SCOPE_ENABLED", raising=False)
    admin_scope.reset_refused_routes()
    calls = []

    class Refused(Exception):
        status = 403
        message = "session lacks the admin scope"

    async def ask():
        calls.append(1)
        raise Refused()

    now = [1000.0]
    monkeypatch.setattr(admin_scope, "_monotonic", lambda: now[0])
    assert asyncio.run(admin_scope.unless_refused("r", ask, "no")) == "no"
    assert asyncio.run(admin_scope.unless_refused("r", ask, "no")) == "no"
    assert len(calls) == 1  # TTL 内不重复问
    now[0] += admin_scope.REFUSAL_TTL_SECONDS + 1
    assert asyncio.run(admin_scope.unless_refused("r", ask, "no")) == "no"
    assert len(calls) == 2  # 授权后到期重问，不永久看不到审批
    admin_scope.reset_refused_routes()


def test_admin_latch_keyed_by_gateway_and_no_duplicate_request(monkeypatch):
    from src.desktop import tray_state
    from src.integrations.openmausbot import admin_scope
    monkeypatch.delenv("JARVIS_OPENMAUSBOT_ADMIN_SCOPE_ENABLED", raising=False)
    admin_scope.reset_refused_routes()
    calls = []

    def fake(base, path, token, **kw):
        calls.append((base, path))
        return (403, None) if path == tray_state.APPROVALS_PENDING_PATH else (200, {})

    monkeypatch.setattr(tray_state, "_request_json", fake)
    tray_state._pending_approvals_request("http://127.0.0.1:1", "tok")
    tray_state._pending_approvals_request("http://127.0.0.1:1", "tok")
    tray_state._pending_approvals_request("http://127.0.0.1:2", "tok")
    approvals = [c for c in calls if c[1] == tray_state.APPROVALS_PENDING_PATH]
    assert len(approvals) == 2  # 同网关闩锁、跨网关不串闩
    admin_scope.reset_refused_routes()


def test_admin_latch_internal_error_does_not_reissue_request(monkeypatch):
    from src.desktop import tray_state
    from src.integrations.openmausbot import admin_scope
    monkeypatch.delenv("JARVIS_OPENMAUSBOT_ADMIN_SCOPE_ENABLED", raising=False)
    admin_scope.reset_refused_routes()
    calls = []

    def fake(base, path, token, **kw):
        calls.append(path)
        return 503, None

    monkeypatch.setattr(tray_state, "_request_json", fake)
    status, _ = tray_state._pending_approvals_request("http://127.0.0.1:1", "tok")
    assert status == 503
    assert calls == [tray_state.APPROVALS_PENDING_PATH]  # 只发一次
    admin_scope.reset_refused_routes()


def test_memory_staged_upstream_format_applied_on_confirm(client):
    h = _auth(client)
    d = _draft(client, h)
    url = f"/v1/workbench/bots/creation-drafts/{d['draft_id']}"
    r = client.patch(url, json={"memory": {"客户偏好": "喜欢简短回复"}},
                     headers=h)
    assert r.status_code == 200, r.text
    r = client.post(f"{url}/confirm", headers=h)
    assert r.status_code == 201, r.text
    bot_id = r.json()["bot"]["id"]
    r = client.get(f"/v1/workbench/bots/{bot_id}/memory", headers=h)
    assert r.status_code == 200, r.text
    texts = [e.get("text") or e.get("content") or "" for e in r.json()["entries"]]
    assert any("喜欢简短回复" in t for t in texts), texts
