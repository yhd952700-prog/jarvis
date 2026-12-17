"""OpenMausBot 真接线证明（feature/openmaus-wire，F 线）。

1. creation_draft -> 工作台 Bot 创建草稿/确认/丢弃端点
   （POST /v1/workbench/bots/creation-drafts[/{id}/confirm]，
   DELETE .../{id}）：草稿不建 Bot，确认经真实创建路径落库，
   flag 默认开、显式关时 503 且直建不受影响。
2. adaptive_poll -> preview 空闲 watchdog
   （src/ai/preview_server.py）：自适应延迟替代固定 5 秒轮询，
   真实 Timer 回调停掉过期预览；flag 关回落旧线程循环。

全部走真实 FastAPI 应用 / 真实预览服务 + 临时目录，不 mock 被接模块。
"""

from __future__ import annotations

import time

import pytest
from fastapi.testclient import TestClient

PASSWORD = "openmaus-wire-test-pass"
DRAFT_ENV = "JARVIS_OPENMAUSBOT_CREATION_DRAFT_ENABLED"
POLL_ENV = "JARVIS_OPENMAUSBOT_ADAPTIVE_POLL_ENABLED"


@pytest.fixture
def env(tmp_path, monkeypatch):
    base = tmp_path
    values = {
        "JARVIS_HUMAN_IDENTITIES_BACKEND": "file",
        "JARVIS_HUMAN_IDENTITIES_FILE": str(base / "identities.json"),
        "JARVIS_HUMAN_IDENTITIES_INTEGRITY_KEY": "openmaus-wire-test-key",
        "JARVIS_AUTH_SECRETS_FILE": str(base / "auth_secrets.json"),
        "JARVIS_WORKBENCH_DB": str(base / "workbench.db"),
        "JARVIS_DATA_DIR": str(base / "data"),
    }
    for key, value in values.items():
        monkeypatch.setenv(key, value)
    monkeypatch.delenv(DRAFT_ENV, raising=False)
    monkeypatch.delenv(POLL_ENV, raising=False)

    import src.gateway.workbench as workbench_module
    import src.kernels.identity as identity_module
    from src.workbench.store import _reset_workbench_store

    monkeypatch.setattr(identity_module, "_global_manager", None)
    _reset_workbench_store()
    with workbench_module._creation_drafts_lock:
        workbench_module._creation_drafts.clear()
    yield values
    with workbench_module._creation_drafts_lock:
        workbench_module._creation_drafts.clear()
    _reset_workbench_store()


@pytest.fixture
def client(env):
    from src.gateway.main import get_app

    with TestClient(get_app()) as test_client:
        yield test_client


def _login(client: TestClient, principal: str) -> dict[str, str]:
    response = client.post(
        "/v1/auth/login", json={"principal": principal, "secret": PASSWORD}
    )
    assert response.status_code == 200, response.text
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


def _register_root(client: TestClient, principal: str = "boss") -> dict[str, str]:
    response = client.post(
        "/v1/accounts/register",
        json={"principal": principal, "password": PASSWORD},
    )
    assert response.status_code == 200, response.text
    return _login(client, principal)


def _create_child(client, headers, principal):
    # manager 角色有写权限：这样验的是草稿 owner 隔离（404），
    # 不是只读 viewer 的写门（403，与 POST /bots 同口径）。
    created = client.post(
        "/v1/accounts",
        json={"principal": principal, "role": "manager"},
        headers=headers,
    )
    assert created.status_code == 200, created.text
    activated = client.post(
        "/v1/accounts/activate",
        json={
            "principal": principal,
            "code": created.json()["activation_code"],
            "password": PASSWORD,
        },
    )
    assert activated.status_code == 200, activated.text
    return _login(client, principal)


def _bot_names(client, headers):
    listed = client.get("/v1/workbench/bots", headers=headers)
    assert listed.status_code == 200, listed.text
    return {b["name"]: b for b in listed.json()["bots"]}


def _make_draft(client, headers, **overrides):
    payload = {"sentence": "整理客户询盘并起草回复", "name": "询盘助理"}
    payload.update(overrides)
    response = client.post(
        "/v1/workbench/bots/creation-drafts", json=payload, headers=headers
    )
    assert response.status_code == 201, response.text
    return response.json()["draft"]


# --------------------------------------------------------------------------- #
# 1. creation_draft -> workbench draft/confirm/discard
# --------------------------------------------------------------------------- #
def test_draft_creates_no_bot_until_confirm(client):
    headers = _register_root(client)
    before = _bot_names(client, headers)
    draft = _make_draft(
        client,
        headers,
        avatar_id="jarvis-family-03",
        advanced={
            "department": "运营",
            "permission_profile_id": "readonly",
            "approval_policy_id": "ask_all",
        },
    )
    assert draft["status"] == "draft_unconfirmed"
    assert draft["employee_id"] is None
    assert draft["avatar_id"] == "jarvis-family-03"
    # 未确认：名册不变，没有这个 Bot。
    assert _bot_names(client, headers).keys() == before.keys()

    confirmed = client.post(
        f"/v1/workbench/bots/creation-drafts/{draft['draft_id']}/confirm",
        headers=headers,
    )
    assert confirmed.status_code == 201, confirmed.text
    body = confirmed.json()
    bot = body["bot"]
    assert body["draft"]["status"] == "confirmed"
    assert body["draft"]["employee_id"] == bot["id"]
    assert bot["name"] == "询盘助理"
    assert bot["job"] == "整理客户询盘并起草回复"
    assert bot["avatar_id"] == "jarvis-family-03"
    assert bot["department"] == "运营"
    security = bot["advanced_config"]["security"]
    assert security["permission_profile"] == "readonly"
    assert security["approval_policy"] == "ask_all"
    # 真落库：列表里能读回同一 Bot。
    assert _bot_names(client, headers)["询盘助理"]["id"] == bot["id"]

    # 一份草稿至多确认一次。
    again = client.post(
        f"/v1/workbench/bots/creation-drafts/{draft['draft_id']}/confirm",
        headers=headers,
    )
    assert again.status_code == 409, again.text
    # 已确认草稿不可丢弃（退休走归档/删除）。
    discard = client.delete(
        f"/v1/workbench/bots/creation-drafts/{draft['draft_id']}",
        headers=headers,
    )
    assert discard.status_code == 409, discard.text


def test_discard_leaves_zero_residue(client):
    headers = _register_root(client)
    draft = _make_draft(client, headers, name="将被丢弃")
    discarded = client.delete(
        f"/v1/workbench/bots/creation-drafts/{draft['draft_id']}",
        headers=headers,
    )
    assert discarded.status_code == 200, discarded.text
    assert "将被丢弃" not in _bot_names(client, headers)
    confirm = client.post(
        f"/v1/workbench/bots/creation-drafts/{draft['draft_id']}/confirm",
        headers=headers,
    )
    assert confirm.status_code == 404, confirm.text


def test_draft_validation_rejects_body_avatar_secret_and_skill_ids(client):
    headers = _register_root(client)
    for payload in (
        {"sentence": "做事", "avatar_id": "jarvis-family-00"},
        {"sentence": "做事", "advanced": {"api_key": "nope"}},
        {"sentence": "做事", "advanced": {"skill_ids": ["x"]}},
        {"sentence": "   "},
    ):
        response = client.post(
            "/v1/workbench/bots/creation-drafts", json=payload, headers=headers
        )
        assert response.status_code == 422, (payload, response.text)


def test_draft_is_owner_scoped(client):
    headers = _register_root(client)
    draft = _make_draft(client, headers)
    child = _create_child(client, headers, "member1")
    for method, url in (
        ("POST", f"/v1/workbench/bots/creation-drafts/{draft['draft_id']}/confirm"),
        ("DELETE", f"/v1/workbench/bots/creation-drafts/{draft['draft_id']}"),
    ):
        response = client.request(method, url, headers=child)
        assert response.status_code == 404, (method, response.text)


def test_flag_off_disables_drafts_but_not_direct_create(client, monkeypatch):
    headers = _register_root(client)
    monkeypatch.setenv(DRAFT_ENV, "0")
    response = client.post(
        "/v1/workbench/bots/creation-drafts",
        json={"sentence": "整理询盘"},
        headers=headers,
    )
    assert response.status_code == 503, response.text
    direct = client.post(
        "/v1/workbench/bots", json={"name": "直建 Bot"}, headers=headers
    )
    assert direct.status_code == 201, direct.text


# --------------------------------------------------------------------------- #
# 2. adaptive_poll -> preview idle watchdog
# --------------------------------------------------------------------------- #
def test_watchdog_delay_adapts_to_nearest_expiry(monkeypatch):
    from src.ai.preview_server import PreviewServerManager

    manager = PreviewServerManager()
    monkeypatch.setenv("JARVIS_PREVIEW_IDLE_SECONDS", "600")
    # 无预览：30 秒复核，不再固定 5 秒空转。
    assert manager._watchdog_delay_ms() == 30_000.0
    now = time.time()
    manager._servers["p1"] = {"last_access": now}
    # 刚访问、600 秒后才过期：封顶 60 秒复核。
    assert manager._watchdog_delay_ms() == 60_000.0
    manager._servers["p1"] = {"last_access": now - 590}
    # 距过期约 10 秒：延迟对齐过期点。
    delay = manager._watchdog_delay_ms()
    assert 9_000.0 < delay <= 10_000.0
    manager._servers["p1"] = {"last_access": now - 601}
    # 已过期：立即唤醒。
    assert manager._watchdog_delay_ms() == 0.0
    monkeypatch.setenv("JARVIS_PREVIEW_IDLE_SECONDS", "0")
    assert manager._watchdog_delay_ms() == 30_000.0


def test_watchdog_scheduler_stops_expired_preview(tmp_path, monkeypatch):
    from src.ai.preview_server import PreviewServerManager

    monkeypatch.delenv(POLL_ENV, raising=False)
    monkeypatch.setenv("JARVIS_PREVIEW_IDLE_SECONDS", "600")
    (tmp_path / "index.html").write_text(
        "<html><title>t</title>hi</html>", encoding="utf-8"
    )
    manager = PreviewServerManager()
    started = manager.start(str(tmp_path), "index.html")
    assert started["success"] is True, started
    try:
        # 真接线：走 AdaptiveScheduler，不起旧固定间隔线程。
        assert manager._watchdog_scheduler is not None
        assert manager._watchdog_scheduler.pending is True
        assert manager._watchdog is None
        # 把预览拨到已空闲过期并缩短空闲窗，重新调度应立即唤醒
        # 并由真实 Timer 回调停掉它（不手动调 tick）。
        monkeypatch.setenv("JARVIS_PREVIEW_IDLE_SECONDS", "1")
        with manager._lock:
            manager._servers[started["preview_id"]]["last_access"] = (
                time.time() - 10
            )
        manager._ensure_watchdog()
        deadline = time.time() + 5
        while time.time() < deadline and manager.active():
            time.sleep(0.05)
        assert manager.active() == []
    finally:
        if manager._watchdog_scheduler is not None:
            manager._watchdog_scheduler.cancel()
        manager.stop(None, reason="test_cleanup")


def test_watchdog_flag_off_restores_legacy_loop(monkeypatch):
    from src.ai.preview_server import PreviewServerManager

    monkeypatch.setenv(POLL_ENV, "0")
    manager = PreviewServerManager()
    manager._ensure_watchdog()
    assert manager._watchdog_scheduler is None
    assert manager._watchdog is not None
    assert manager._watchdog.is_alive()
