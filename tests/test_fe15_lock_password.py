"""fe15 片A: 操作台设锁密码专门流程真接 (防锁死补齐).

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


# --- 防锁死: 未设密码不得锁定 -------------------------------------------

def test_fe15_lock_without_password_refused(store):
    with pytest.raises(ValueError):
        ops.lock_console(store=store)
    assert ops.lock_status(store=store)["locked"] is False


def test_fe15_gateway_lock_without_password_400(store):
    resp = _client(store).post("/v1/ops/lock")
    assert resp.status_code == 400
    assert resp.json()["detail"]["code"] == "ops_lock_no_password"
    # Not locked: other ops endpoints stay reachable (no lockout).
    assert _client(store).get("/v1/ops/lock/status").json()["locked"] is False


# --- 设锁 / 改密验当前 ----------------------------------------------------

def test_fe15_set_then_change_requires_current(store):
    ops.set_lock_password("first-pw-1", store=store)
    raw = store.path.read_text(encoding="utf-8")
    assert "first-pw-1" not in raw  # hash only, never plaintext
    with pytest.raises(PermissionError):
        ops.set_lock_password("second-pw-2", store=store)
    with pytest.raises(PermissionError):
        ops.set_lock_password("second-pw-2", current_password="wrong",
                              store=store)
    ops.set_lock_password("second-pw-2", current_password="first-pw-1",
                          store=store)
    ops.lock_console(store=store)
    with pytest.raises(PermissionError):
        ops.unlock_console("first-pw-1", store=store)
    ops.unlock_console("second-pw-2", store=store)
    assert ops.lock_status(store=store)["locked"] is False


def test_fe15_short_password_refused(store):
    with pytest.raises(ValueError):
        ops.set_lock_password("12345", store=store)
    assert ops.lock_status(store=store)["password_set"] is False


def test_fe15_gateway_change_wrong_current_403(store):
    client = _client(store)
    assert client.post("/v1/ops/lock/set-password",
                       json={"password": "first-pw-1"}).status_code == 200
    resp = client.post("/v1/ops/lock/set-password",
                       json={"password": "second-pw-2"})
    assert resp.status_code == 403
    assert resp.json()["detail"]["code"] == "ops_lock_bad_current"
    resp = client.post(
        "/v1/ops/lock/set-password",
        json={"password": "second-pw-2", "current_password": "first-pw-1"})
    assert resp.status_code == 200
    assert resp.json()["password_set"] is True


# --- 解除锁密码 ------------------------------------------------------------

def test_fe15_clear_requires_current_and_unlocks_state(store):
    ops.set_lock_password("first-pw-1", store=store)
    with pytest.raises(PermissionError):
        ops.clear_lock_password("wrong", store=store)
    status = ops.clear_lock_password("first-pw-1", store=store)
    assert status["password_set"] is False
    assert status["locked"] is False
    with pytest.raises(ValueError):  # cleared: locking refused again
        ops.lock_console(store=store)


def test_fe15_gateway_clear_while_locked_423(store):
    client = _client(store)
    client.post("/v1/ops/lock/set-password", json={"password": "first-pw-1"})
    client.post("/v1/ops/lock")
    resp = client.post("/v1/ops/lock/clear-password",
                       json={"password": "first-pw-1"})
    assert resp.status_code == 423  # must unlock first, no bypass
    client.post("/v1/ops/unlock", json={"password": "first-pw-1"})
    resp = client.post("/v1/ops/lock/clear-password",
                       json={"password": "first-pw-1"})
    assert resp.status_code == 200
    assert resp.json()["password_set"] is False


def test_fe15_gateway_non_owner_refused(store):
    client = _client(store, root=False)
    assert client.post("/v1/ops/lock/set-password",
                       json={"password": "first-pw-1"}).status_code == 403
    assert client.post("/v1/ops/lock/clear-password",
                       json={"password": "first-pw-1"}).status_code == 403
    assert client.get("/v1/ops/lock/status").status_code == 403


# --- 解锁限速 ---------------------------------------------------------------

def test_fe15_unlock_rate_limited_after_repeated_failures(store):
    ops.set_lock_password("first-pw-1", store=store)
    ops.lock_console(store=store)
    for _ in range(5):
        with pytest.raises(PermissionError):
            ops.unlock_console("wrong", store=store)
    # Even the correct password waits out the cooldown.
    with pytest.raises(ops.OpsLockRateLimited):
        ops.unlock_console("first-pw-1", store=store)
    status = ops.lock_status(store=store)
    assert status["locked"] is True
    assert status["unlock_cooldown_seconds"] > 0


def test_fe15_gateway_unlock_rate_limited_429(store):
    client = _client(store)
    client.post("/v1/ops/lock/set-password", json={"password": "first-pw-1"})
    client.post("/v1/ops/lock")
    for _ in range(5):
        assert client.post("/v1/ops/unlock",
                           json={"password": "wrong"}).status_code == 403
    resp = client.post("/v1/ops/unlock", json={"password": "first-pw-1"})
    assert resp.status_code == 429
    assert resp.json()["detail"]["code"] == "ops_lock_rate_limited"


def test_fe15_successful_unlock_resets_failures(store):
    ops.set_lock_password("first-pw-1", store=store)
    ops.lock_console(store=store)
    for _ in range(4):
        with pytest.raises(PermissionError):
            ops.unlock_console("wrong", store=store)
    ops.unlock_console("first-pw-1", store=store)
    ops.lock_console(store=store)
    for _ in range(4):  # counter was reset: still not rate-limited
        with pytest.raises(PermissionError):
            ops.unlock_console("wrong", store=store)
    ops.unlock_console("first-pw-1", store=store)


# --- 前端真接契约 -----------------------------------------------------------

def test_fe15_frontend_lock_flow_wired():
    settings = (ROOT / "frontend/src/workbench/settings-island.tsx").read_text(
        encoding="utf-8")
    for needle in ('sec("opsCurrentPw"', 'sec("opsNewPw"',
                   'sec("opsNewPw2"', '"ops-set-password"',
                   '"ops-clear-password"', "设锁/改密码", "解除锁密码",
                   "lockText"):
        assert needle in settings, needle
    # Deferred honest text retired: the flow now exists.
    assert "操作台设锁密码（防锁死，待专门" not in settings
    assert settings.count("未接通") == 2  # dark + English only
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
    assert author.count("innerHTML") == 0
    assert author.count("data-act") == 0
    assert author.count("addEventListener") == 1
    assert author.count("!important") == 0
