"""fe15 操作台锁（批3归一主人凭据，2026-12-21 Hughes 组6批准）.

Backend contract already existed (PBKDF2 hash on disk, owner gate,
423 while locked); the deferred piece was the dedicated set/change/
clear flow. Lockout gaps closed here, negative tests first:
no-password lock refused, change requires current password, clear
requires current password and cannot run while locked, unlock is
rate-limited after repeated failures. Frontend: settings island
same card, adapter single channel, secrets transient only.
"""
from __future__ import annotations

from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from src.ai import ops_console as ops
from src.ai.ops_console import OpsStateStore

ROOT = Path(__file__).resolve().parents[1]
HTML = (ROOT / "ui2-clean/index.html").read_text(encoding="utf-8")


@pytest.fixture()
def store(tmp_path):
    return OpsStateStore(tmp_path / "ops.json")


@pytest.fixture(autouse=True)
def _no_audit(monkeypatch):
    monkeypatch.setattr(ops, "_audit", lambda *a, **k: None)


def _client(store, root=True):
    from src.gateway.ai_management import GoalViewer
    from src.gateway.ops_console import build_router

    viewer = (GoalViewer(principal="root", subtree=("root",), is_root=True)
              if root else GoalViewer(principal="bob", subtree=("bob",)))
    app = FastAPI()
    app.include_router(build_router(viewer_dependency=lambda: viewer,
                                    store=store))
    return TestClient(app, raise_server_exceptions=False)



def _seed_legacy_password(store, password="first-pw-1"):
    """模拟批3前已落盘的旧独立锁密码哈希（迁移路径种子）。"""
    import hashlib, secrets as _secrets
    salt = _secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), bytes.fromhex(salt), 120_000).hex()
    def fn(data):
        rec = dict(data.get("lock") or {})
        rec.update({"salt": salt, "hash": digest})
        data["lock"] = rec
    store._mutate(fn)


# --- 防锁死: 无主人凭据且无旧密码不得锁定 --------------------------------

def test_fe15_lock_without_password_refused(store):
    with pytest.raises(ValueError):
        ops.lock_console(store=store)
    assert ops.lock_status(store=store)["locked"] is False


def test_fe15_gateway_lock_without_password_400(store):
    resp = _client(store).post("/v1/ops/lock")
    assert resp.status_code == 400
    assert resp.json()["detail"]["code"] == "ops_lock_no_password"
    assert _client(store).get("/v1/ops/lock/status").json()["locked"] is False


# --- 批3: 独立锁密码退役 ---------------------------------------------------

def test_b85_set_clear_password_connect_owner_credential(store, tmp_path, monkeypatch):
    # b85: buttons connect to unified owner credential (no second store)
    monkeypatch.setenv("JARVIS_AUTH_SECRETS_FILE", str(tmp_path / "auth.json"))
    client = _client(store)
    assert client.post("/v1/ops/lock/set-password",
                       json={"password": "first-pw-1"}).status_code == 200
    status = client.get("/v1/ops/lock/status").json()
    assert status["password_set"] is True
    assert status["credential_source"] == "owner"
    # change requires current
    assert client.post("/v1/ops/lock/set-password",
                       json={"password": "second-pw-2"}).status_code == 403
    assert client.post("/v1/ops/lock/set-password", json={
        "password": "second-pw-2",
        "current_password": "first-pw-1"}).status_code == 200
    # lock + unlock with the same credential, clear requires current
    assert client.post("/v1/ops/lock").status_code == 200
    assert client.post("/v1/ops/lock/clear-password",
                       json={"password": "second-pw-2"}).status_code == 423
    assert client.post("/v1/ops/unlock",
                       json={"password": "second-pw-2"}).status_code == 200
    assert client.post("/v1/ops/lock/clear-password",
                       json={"password": "wrong-pw"}).status_code == 403
    assert client.post("/v1/ops/lock/clear-password",
                       json={"password": "second-pw-2"}).status_code == 200
    assert client.get("/v1/ops/lock/status").json()["password_set"] is False
    assert not hasattr(ops, "set_lock_password")  # no independent store revived


def test_batch3_unlock_with_owner_credential_verifier(store):
    ops.lock_console(can_unlock=True, store=store)
    with pytest.raises(PermissionError):
        ops.unlock_console("wrong", verifier=lambda pw: pw == "owner-pw",
                           store=store)
    ops.unlock_console("owner-pw", verifier=lambda pw: pw == "owner-pw",
                       store=store)
    assert ops.lock_status(store=store)["locked"] is False


def test_batch3_legacy_password_unlocks_once_and_is_cleared(store):
    _seed_legacy_password(store)
    assert ops.lock_status(store=store)["password_set"] is True
    ops.lock_console(store=store)  # 旧密码在位可锁，不锁死
    ops.unlock_console("first-pw-1", store=store)
    status = ops.lock_status(store=store)
    assert status["locked"] is False
    assert status["password_set"] is False  # 迁移完成，旧哈希已清
    with pytest.raises(ValueError):  # 清后无主人凭据不得再锁
        ops.lock_console(store=store)


def test_batch3_gateway_non_owner_refused(store):
    client = _client(store, root=False)
    assert client.get("/v1/ops/lock/status").status_code == 403
    assert client.post("/v1/ops/lock").status_code == 403
    assert client.post("/v1/ops/unlock",
                       json={"password": "x"}).status_code == 403


# --- 解锁限速 ---------------------------------------------------------------

def test_fe15_unlock_rate_limited_after_repeated_failures(store):
    _seed_legacy_password(store)
    ops.lock_console(store=store)
    for _ in range(5):
        with pytest.raises(PermissionError):
            ops.unlock_console("wrong", store=store)
    with pytest.raises(ops.OpsLockRateLimited):
        ops.unlock_console("first-pw-1", store=store)
    status = ops.lock_status(store=store)
    assert status["locked"] is True
    assert status["unlock_cooldown_seconds"] > 0


def test_fe15_gateway_unlock_rate_limited_429(store):
    _seed_legacy_password(store)
    client = _client(store)
    assert client.post("/v1/ops/lock").status_code == 200
    for _ in range(5):
        assert client.post("/v1/ops/unlock",
                           json={"password": "wrong"}).status_code == 403
    resp = client.post("/v1/ops/unlock", json={"password": "first-pw-1"})
    assert resp.status_code == 429
    assert resp.json()["detail"]["code"] == "ops_lock_rate_limited"


def test_fe15_successful_unlock_resets_failures(store):
    _seed_legacy_password(store)
    verifier = lambda pw: pw == "owner-pw"  # noqa: E731
    ops.lock_console(can_unlock=True, store=store)
    for _ in range(4):
        with pytest.raises(PermissionError):
            ops.unlock_console("wrong", verifier=verifier, store=store)
    ops.unlock_console("owner-pw", verifier=verifier, store=store)
    ops.lock_console(can_unlock=True, store=store)
    for _ in range(4):
        with pytest.raises(PermissionError):
            ops.unlock_console("wrong", verifier=verifier, store=store)
    ops.unlock_console("owner-pw", verifier=verifier, store=store)


# --- 前端真接契约 -----------------------------------------------------------

def test_fe15_frontend_lock_flow_wired():
    settings = (ROOT / "frontend/src/workbench/settings-island.tsx").read_text(
        encoding="utf-8")
    for needle in ('sec("opsCurrentPw"', 'sec("opsNewPw"',
                   'sec("opsNewPw2"', '"ops-set-password"',
                   '"ops-clear-password"', "设置/修改主人凭据", "解除主人凭据",
                   "lockText"):
        assert needle in settings, needle
    # Deferred honest text retired: the flow now exists.
    assert "操作台设锁密码（防锁死，待专门" not in settings
    # 「未接通」只有收件箱诚实说明同一句两份（搜索索引 + 渲染 sub），非设锁延期
    assert settings.count("未接通") == 2
    assert settings.count("收件箱未接通时后端如实返回未连接") == 2
    for needle in ("function opsSetLockPassword(body)",
                   "function opsClearLockPassword(body)",
                   '"/v1/ops/lock/set-password"',
                   '"/v1/ops/lock/clear-password"',
                   "opsSetLockPassword: opsSetLockPassword",
                   "opsClearLockPassword: opsClearLockPassword",
                   'kind==="ops-set-password"',
                   'kind==="ops-clear-password"',
                   "尚未设锁密码"):
        assert needle in HTML, needle
    # Secrets never persisted: lock password fields are transient
    # island secrets cleared after every attempt, never localStorage.
    for line in HTML.splitlines():
        if "localStorage" in line:
            assert "opsNewPw" not in line and "opsCurrentPw" not in line
    assert HTML.count("p35fClearSecrets()") >= 4
    author = HTML.split("/*__JARVIS_ISLANDS_START__*/")[0] + \
        HTML.split("/*__JARVIS_ISLANDS_END__*/")[-1]
    # ci-g 2026-12-21: Living3D overlay (定版恢复) is host author code:
    # 5 innerHTML (static template/clear) + 7 !important exact-locked (ci-ddA beauty2 batch5 calendar +3),
    # any growth still fails.
    assert author.count("innerHTML") == 7
    assert author.count("data-act") == 0
    assert author.count("addEventListener") == 3  # DOMContentLoaded + JarvisClean.on dispatch + batchC adv fold toggle (2fb383c02), exact-locked
    assert author.count("!important") == 10
