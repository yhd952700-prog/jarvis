"""离席自动锁（R7-W1 规格附录 B 第 383 项；FULLMARKS Step2-Early E9）。

覆盖：闲置超时配置（默认/env/持久化/夹取/0 关闭）、手动锁定与
423 强制、status 端点锁定时可查、再认证解锁（错密码仍锁定、
正确密码解锁并换发新令牌对）、闲置超时自动锁定、超时前操作
重置计时不误锁、设置端点机主专属与校验。

夹具复用 test_gateway_auth.py 的隔离模式（身份 + 凭据双存储隔离、
单例复位），另隔离 account_settings.json 与 idle_lock.json。
"""

from __future__ import annotations

import json
import time

import pytest
from fastapi.testclient import TestClient

from src.gateway import auth, idle_lock
from src.gateway.main import get_app
from tests.auth_fixture import login_response

PASSWORD = "Idle-Lock-Test-1"
WRONG_PASSWORD = "Idle-Lock-Wrong-1"


@pytest.fixture
def idle_env(monkeypatch, tmp_path):
    """隔离身份/凭据/设置/显式锁四处存储，复位单例与节流。"""
    humans_file = tmp_path / "human_identities.json"
    secrets_file = tmp_path / "auth_secrets.json"
    settings_file = tmp_path / "account_settings.json"
    locks_file = tmp_path / "idle_lock.json"
    monkeypatch.setenv("JARVIS_HUMAN_IDENTITIES_FILE", str(humans_file))
    monkeypatch.setenv("JARVIS_HUMAN_IDENTITIES_BACKEND", "file")
    monkeypatch.setenv("JARVIS_AUTH_SECRETS_FILE", str(secrets_file))
    monkeypatch.setenv("JARVIS_ACCOUNT_SETTINGS_FILE", str(settings_file))
    monkeypatch.setenv("JARVIS_IDLE_LOCK_FILE", str(locks_file))
    monkeypatch.delenv("JARVIS_AUTH_TTL_SECONDS", raising=False)
    monkeypatch.delenv("JARVIS_IDLE_LOCK_TIMEOUT_SECONDS", raising=False)

    import src.kernels.identity as identity_module

    monkeypatch.setattr(identity_module, "_global_manager", None)
    auth.reset_throttle()
    idle_lock.reset_for_tests()
    try:
        yield {
            "humans_file": humans_file,
            "secrets_file": secrets_file,
            "settings_file": settings_file,
            "locks_file": locks_file,
        }
    finally:
        monkeypatch.setattr(identity_module, "_global_manager", None)
        auth.reset_throttle()
        idle_lock.reset_for_tests()


@pytest.fixture
def client(idle_env):
    with TestClient(get_app()) as test_client:
        yield test_client


def _register_human(principal: str, password: str = PASSWORD):
    """注册可登录人类身份 + 凭据（无账号树时为单人模式独立根）。"""
    from src.kernels.identity import get_identity_manager

    identity = get_identity_manager().create_human_identity(principal)
    assert identity is not None, f"{principal} should not already exist"
    assert auth.resolve_secret_store().set_credential(principal, password)


def _login(client, principal: str, password: str = PASSWORD):
    resp = login_response(principal=principal, secret=password, client="web")
    assert resp.status_code == 200, resp.text
    return resp.json()["access_token"]


def _auth_headers(token: str):
    return {
        "X-Jarvis-Token": f"Bearer {token}",
        "Authorization": f"Bearer {token}",
    }


# ---------------------------------------------------------------------------
# 配置
# ---------------------------------------------------------------------------


def test_idle_timeout_default_is_900(idle_env):
    assert idle_lock.idle_timeout_seconds() == 900


def test_idle_timeout_env_wins_and_clamps(monkeypatch, idle_env):
    monkeypatch.setenv("JARVIS_IDLE_LOCK_TIMEOUT_SECONDS", "120")
    assert idle_lock.idle_timeout_seconds() == 120
    monkeypatch.setenv("JARVIS_IDLE_LOCK_TIMEOUT_SECONDS", "30")
    assert idle_lock.idle_timeout_seconds() == 60  # 下限夹取
    monkeypatch.setenv("JARVIS_IDLE_LOCK_TIMEOUT_SECONDS", "999999")
    assert idle_lock.idle_timeout_seconds() == 8 * 3600  # 上限夹取
    monkeypatch.setenv("JARVIS_IDLE_LOCK_TIMEOUT_SECONDS", "0")
    assert idle_lock.idle_timeout_seconds() == 0  # 0 = 关闭
    monkeypatch.setenv("JARVIS_IDLE_LOCK_TIMEOUT_SECONDS", "abc")
    assert idle_lock.idle_timeout_seconds() == 900  # 非法退回默认


def test_idle_timeout_settings_file_persists_and_env_wins(
    monkeypatch, idle_env
):
    assert idle_lock.set_idle_timeout_seconds(300) == 300
    assert idle_lock.idle_timeout_seconds() == 300
    stored = json.loads(idle_env["settings_file"].read_text())
    assert stored["idle_lock_timeout_seconds"] == 300
    monkeypatch.setenv("JARVIS_IDLE_LOCK_TIMEOUT_SECONDS", "600")
    assert idle_lock.idle_timeout_seconds() == 600  # env 优先于文件
    monkeypatch.delenv("JARVIS_IDLE_LOCK_TIMEOUT_SECONDS")
    assert idle_lock.idle_timeout_seconds() == 300


def test_set_idle_timeout_rejects_out_of_range(idle_env):
    for bad in (-5, 1, 30, 59, 28801, "x", None):
        with pytest.raises(ValueError):
            idle_lock.set_idle_timeout_seconds(bad)  # type: ignore[arg-type]
    assert idle_lock.set_idle_timeout_seconds(0) == 0
    assert idle_lock.set_idle_timeout_seconds(60) == 60
    assert idle_lock.set_idle_timeout_seconds(28800) == 28800


# ---------------------------------------------------------------------------
# 手动锁 / 423 强制 / 再认证解锁
# ---------------------------------------------------------------------------


def test_manual_lock_enforces_423_and_unlock_restores(client, idle_env):
    _register_human("alice")
    token = _login(client, "alice")

    me = client.get("/v1/auth/me", headers=_auth_headers(token))
    assert me.status_code == 200, me.text

    locked = client.post(
        "/v1/me/session/lock", json={}, headers=_auth_headers(token)
    )
    assert locked.status_code == 200, locked.text
    assert locked.json()["locked"] is True
    assert locked.json()["locked_reason"] == "manual"

    # 锁定时已认证请求一律 423 SESSION_LOCKED（网关错误体为摊平形态：
    # code/message 在顶层，见 account_context.structured_error_body）。
    me = client.get("/v1/auth/me", headers=_auth_headers(token))
    assert me.status_code == 423, me.text
    assert me.json()["code"] == "SESSION_LOCKED"

    # 锁定时重复锁定幂等；状态端点仍可查。
    again = client.post(
        "/v1/me/session/lock", json={}, headers=_auth_headers(token)
    )
    assert again.status_code == 200, again.text
    status = client.get("/v1/me/session/idle-lock", headers=_auth_headers(token))
    assert status.status_code == 200, status.text
    assert status.json()["locked"] is True
    assert status.json()["locked_reason"] == "manual"

    # 错密码解锁失败，锁保持。
    bad = client.post(
        "/v1/me/session/unlock",
        json={"secret": WRONG_PASSWORD},
        headers=_auth_headers(token),
    )
    assert bad.status_code == 401, bad.text
    status = client.get("/v1/me/session/idle-lock", headers=_auth_headers(token))
    assert status.json()["locked"] is True

    # 正确密码解锁：换发新令牌对，后续请求恢复。
    ok = client.post(
        "/v1/me/session/unlock",
        json={"secret": PASSWORD},
        headers=_auth_headers(token),
    )
    assert ok.status_code == 200, ok.text
    body = ok.json()
    assert body["unlocked"] is True
    assert body["was_locked"] is True
    assert body["access_token"]
    assert body["access_token"] != token

    me = client.get("/v1/auth/me", headers=_auth_headers(body["access_token"]))
    assert me.status_code == 200, me.text
    status = client.get(
        "/v1/me/session/idle-lock", headers=_auth_headers(body["access_token"])
    )
    assert status.json()["locked"] is False


def test_explicit_lock_survives_state_reset_but_not_unlock(client, idle_env):
    """显式锁落盘：进程内状态复位后仍锁定（落盘在读），解锁后清除。"""
    _register_human("bob")
    token = _login(client, "bob")
    locked = client.post(
        "/v1/me/session/lock", json={}, headers=_auth_headers(token)
    )
    assert locked.status_code == 200, locked.text
    assert json.loads(idle_env["locks_file"].read_text())["bob"]["reason"] == "manual"

    idle_lock.reset_for_tests()
    me = client.get("/v1/auth/me", headers=_auth_headers(token))
    assert me.status_code == 423, me.text

    ok = client.post(
        "/v1/me/session/unlock",
        json={"secret": PASSWORD},
        headers=_auth_headers(token),
    )
    assert ok.status_code == 200, ok.text
    assert json.loads(idle_env["locks_file"].read_text()) == {}


def test_unlock_without_lock_still_reauthenticates(client, idle_env):
    """未锁定时解锁即一次再认证：照常换发新令牌对。"""
    _register_human("carol")
    token = _login(client, "carol")
    ok = client.post(
        "/v1/me/session/unlock",
        json={"secret": PASSWORD},
        headers=_auth_headers(token),
    )
    assert ok.status_code == 200, ok.text
    assert ok.json()["unlocked"] is True
    assert ok.json()["was_locked"] is False


# ---------------------------------------------------------------------------
# 闲置超时自动锁 + 活动重置
# ---------------------------------------------------------------------------


def test_idle_timeout_locks_and_activity_resets(
    monkeypatch, client, idle_env
):
    """超时前操作不误锁：1 秒时操作一次，计时重置；再静置超 2 秒即锁。"""
    monkeypatch.setattr(idle_lock, "MIN_IDLE_LOCK_TIMEOUT_SECONDS", 1)
    monkeypatch.setenv("JARVIS_IDLE_LOCK_TIMEOUT_SECONDS", "2")
    _register_human("dave")
    token = _login(client, "dave")
    headers = _auth_headers(token)

    assert client.get("/v1/auth/me", headers=headers).status_code == 200
    time.sleep(1.0)
    # 1 秒时一次操作：计时重置，此刻仍未锁。
    assert client.get("/v1/auth/me", headers=headers).status_code == 200
    time.sleep(1.5)
    # 距上次操作 1.5 秒 < 2 秒：仍未锁，且本次操作再次重置计时。
    assert client.get("/v1/auth/me", headers=headers).status_code == 200
    time.sleep(2.5)
    # 距上次操作 2.5 秒 > 2 秒：自动锁，423。
    me = client.get("/v1/auth/me", headers=headers)
    assert me.status_code == 423, me.text
    assert me.json()["code"] == "SESSION_LOCKED"
    status = client.get("/v1/me/session/idle-lock", headers=headers)
    assert status.status_code == 200, status.text
    assert status.json()["locked"] is True
    assert status.json()["locked_reason"] == "idle_timeout"

    # 再认证后恢复。
    ok = client.post(
        "/v1/me/session/unlock", json={"secret": PASSWORD}, headers=headers
    )
    assert ok.status_code == 200, ok.text
    me = client.get(
        "/v1/auth/me", headers=_auth_headers(ok.json()["access_token"])
    )
    assert me.status_code == 200, me.text


def test_idle_lock_disabled_by_zero_timeout(monkeypatch, client, idle_env):
    """超时 0 = 关闭闲置锁：久置也不锁。"""
    monkeypatch.setattr(idle_lock, "MIN_IDLE_LOCK_TIMEOUT_SECONDS", 1)
    monkeypatch.setenv("JARVIS_IDLE_LOCK_TIMEOUT_SECONDS", "0")
    _register_human("erin")
    token = _login(client, "erin")
    headers = _auth_headers(token)
    time.sleep(1.5)
    assert client.get("/v1/auth/me", headers=headers).status_code == 200
    status = client.get("/v1/me/session/idle-lock", headers=headers)
    assert status.json()["locked"] is False
    assert status.json()["enabled"] is False


# ---------------------------------------------------------------------------
# 设置端点：机主专属 + 校验 + 持久化
# ---------------------------------------------------------------------------


def test_idle_lock_settings_owner_only_and_validated(client, idle_env):
    _register_human("frank")
    token = _login(client, "frank")  # 无账号树：单人模式独立根即机主
    headers = _auth_headers(token)

    bad = client.put(
        "/v1/me/session/idle-lock/settings",
        json={"idle_timeout_seconds": 30},
        headers=headers,
    )
    assert bad.status_code == 400, bad.text

    ok = client.put(
        "/v1/me/session/idle-lock/settings",
        json={"idle_timeout_seconds": 300},
        headers=headers,
    )
    assert ok.status_code == 200, ok.text
    assert ok.json() == {"idle_timeout_seconds": 300, "enabled": True}
    assert idle_lock.idle_timeout_seconds() == 300

    off = client.put(
        "/v1/me/session/idle-lock/settings",
        json={"idle_timeout_seconds": 0},
        headers=headers,
    )
    assert off.status_code == 200, off.text
    assert off.json() == {"idle_timeout_seconds": 0, "enabled": False}

    # 未登录不得改设置。
    anon = client.put(
        "/v1/me/session/idle-lock/settings", json={"idle_timeout_seconds": 300}
    )
    assert anon.status_code == 401, anon.text


def test_idle_lock_settings_member_forbidden(client, idle_env):
    """树内成员（非根）改设置回 403；根账号可改。"""
    from src.kernels.identity import get_identity_manager

    manager = get_identity_manager()
    manager.register_root_account("boss")
    manager.create_member_account("boss", "member1")
    assert auth.resolve_secret_store().set_credential("boss", PASSWORD)
    assert auth.resolve_secret_store().set_credential("member1", PASSWORD)

    member_token = _login(client, "member1")
    denied = client.put(
        "/v1/me/session/idle-lock/settings",
        json={"idle_timeout_seconds": 300},
        headers=_auth_headers(member_token),
    )
    assert denied.status_code == 403, denied.text

    boss_token = _login(client, "boss")
    ok = client.put(
        "/v1/me/session/idle-lock/settings",
        json={"idle_timeout_seconds": 300},
        headers=_auth_headers(boss_token),
    )
    assert ok.status_code == 200, ok.text


def test_idle_lock_status_unauthenticated_is_401(client, idle_env):
    assert client.get("/v1/me/session/idle-lock").status_code == 401
    assert client.post("/v1/me/session/lock", json={}).status_code == 401
    assert (
        client.post("/v1/me/session/unlock", json={"secret": PASSWORD}).status_code
        == 401
    )
