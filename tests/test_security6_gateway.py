"""安全簇6项网关接通回归（2026-12-24）。

会话注册表/HMAC签验/防篡改审计链/硬件钥匙账本/隐私预算/分级限流：
真路由+库判定唯一权威+状态落盘恢复；Space隔离、假Space404、
缺space422、未知tier422、密钥/明文/session_id不回显、诚实字段。
"""
from __future__ import annotations

import hashlib
import hmac as hmac_mod
import json

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from src.gateway import security_cluster
from src.gateway.ai_management import GoalViewer

VAULT_KEY = "vault-hmac-key-value-do-not-echo"
FP = "a" * 64


class FakeVault:
    """真实条目形状：env 条目 fields.name/value + entry space_id。

    hmac-key 绑定 sp1；legacy-key 无归属不借用。
    """

    _entries = {
        "vault/entry/e1": {"id": "e1", "type": "env", "label": "k",
                           "space_id": "sp1",
                           "fields": {"name": "hmac-key",
                                      "value": VAULT_KEY}},
        "vault/entry/e2": {"id": "e2", "type": "env", "label": "k2",
                           "fields": {"name": "legacy-key",
                                      "value": VAULT_KEY}},
    }

    def list(self, space_id=None):
        return list(self._entries)

    def get(self, name, space_id=None):
        entry = self._entries.get(name)
        return json.dumps(entry) if entry else None


def _client(viewer, monkeypatch, tmp_path):
    state = security_cluster._Security6State(
        path=tmp_path / "security-cluster-state.json")
    monkeypatch.setattr(security_cluster, "_get_state", lambda: state)
    monkeypatch.setattr(security_cluster, "_get_vault_store",
                        lambda: FakeVault())
    monkeypatch.setattr(
        security_cluster, "_space_agent_ids",
        lambda space_id: {"sp1": ["bot1"], "sp2": ["bot2"]}.get(space_id))
    app = FastAPI()
    app.include_router(
        security_cluster.build_router(viewer_dependency=lambda: viewer))
    return TestClient(app, raise_server_exceptions=False), state


@pytest.fixture()
def root(monkeypatch, tmp_path):
    client, _state = _client(
        GoalViewer(principal="root1", subtree=("root1",), is_root=True),
        monkeypatch, tmp_path)
    return client


@pytest.fixture()
def member(monkeypatch, tmp_path):
    client, _state = _client(
        GoalViewer(principal="child", subtree=("child",), is_root=False),
        monkeypatch, tmp_path)
    return client


def test_sessions_lifecycle_space_isolated(root, member, tmp_path):
    assert member.post("/v1/security/sessions", json={
        "space_id": "sp1", "subject": "alice"}).status_code == 403
    r = root.post("/v1/security/sessions", json={
        "space_id": "sp1", "subject": "alice"})
    assert r.status_code == 201, r.text
    sid = r.json()["session_id"]
    assert r.json()["stored"] == "sha256_hash_only"
    assert r.json()["durable"] is True
    # 落盘只有哈希，无明文 session_id
    raw = (tmp_path / "security-cluster-state.json").read_text()
    assert sid not in raw
    assert hashlib.sha256(sid.encode()).hexdigest() in raw
    # 本 Space 校验过，跨 Space 不过且不回显
    r = root.post("/v1/security/sessions/validate", json={
        "space_id": "sp1", "session_id": sid})
    assert r.json() == {"valid": True, "space_id": "sp1",
                        "session_id_echoed": False}
    r = root.post("/v1/security/sessions/validate", json={
        "space_id": "sp2", "session_id": sid})
    assert r.json()["valid"] is False and sid not in r.text
    # 列表只见本 Space 元数据
    r = root.get("/v1/security/sessions", params={"space_id": "sp1"})
    assert r.json()["count"] == 1 and sid not in r.text
    r = root.get("/v1/security/sessions", params={"space_id": "sp2"})
    assert r.json()["count"] == 0
    # 撤销后失效
    r = root.post("/v1/security/sessions/revoke-all", json={
        "space_id": "sp1", "subject": "alice"})
    assert r.json()["revoked_count"] == 1
    r = root.post("/v1/security/sessions/validate", json={
        "space_id": "sp1", "session_id": sid})
    assert r.json()["valid"] is False


def test_hmac_sign_verify_vault_key_no_echo(root):
    r = root.post("/v1/security/hmac/sign", json={
        "space_id": "sp1", "key_name": "hmac-key", "data": "hello"})
    assert r.status_code == 200, r.text
    expect = hmac_mod.new(VAULT_KEY.encode(), b"hello",
                          hashlib.sha256).hexdigest()
    assert r.json()["signature_hex"] == expect
    assert r.json()["key_echoed"] is False
    assert VAULT_KEY not in r.text
    r = root.post("/v1/security/hmac/verify", json={
        "space_id": "sp1", "key_name": "hmac-key", "data": "hello",
        "signature_hex": expect})
    assert r.json()["ok"] is True and VAULT_KEY not in r.text
    r = root.post("/v1/security/hmac/verify", json={
        "space_id": "sp1", "key_name": "hmac-key", "data": "tampered",
        "signature_hex": expect})
    assert r.json()["ok"] is False
    # 跨 Space / legacy 全局条目 / 不存在：同形不可见
    for space_id, key_name in (("sp2", "hmac-key"),
                               ("sp1", "legacy-key"),
                               ("sp1", "nope")):
        r = root.post("/v1/security/hmac/sign", json={
            "space_id": space_id, "key_name": key_name, "data": "x"})
        assert r.json()["ok"] is False, (space_id, key_name)
        assert r.json()["reason"] == "key_not_found_or_not_visible"
        assert VAULT_KEY not in r.text


def test_audit_chain_append_verify_space_isolated(root):
    r = root.post("/v1/security/audit-chain/append", json={
        "space_id": "sp1", "event_type": "login", "actor": "alice",
        "detail": {"result": "ok"}})
    assert r.status_code == 201, r.text
    assert r.json()["verify"]["ok"] is True
    assert r.json()["runtime_audit_trail"] is False
    assert r.json()["offsite_copy"] is False
    r = root.post("/v1/security/audit-chain/append", json={
        "space_id": "sp1", "event_type": "export", "detail": {}})
    assert r.json()["verify"] == {
        "ok": True, "records": 2,
        "head": r.json()["record"]["hash"]}
    # 跨 Space 链为空
    r = root.get("/v1/security/audit-chain", params={"space_id": "sp2"})
    assert r.json()["count"] == 0
    r = root.get("/v1/security/audit-chain", params={"space_id": "sp1"})
    assert r.json()["count"] == 2 and r.json()["verify"]["ok"] is True
    # 明文字段拒绝且不回显
    r = root.post("/v1/security/audit-chain/append", json={
        "space_id": "sp1", "event_type": "x",
        "detail": {"api_key": VAULT_KEY}})
    assert r.status_code == 422 and VAULT_KEY not in r.text


def test_hardware_keys_ledger_no_private(root):
    r = root.post("/v1/security/hardware-keys", json={
        "space_id": "sp1", "credential_id": "hk1",
        "public_key_fingerprint": FP, "label": "yubikey"})
    assert r.status_code == 201, r.text
    assert r.json()["webauthn_ceremony"] is False
    assert r.json()["private_key_stored"] is False
    r = root.get("/v1/security/hardware-keys", params={"space_id": "sp1"})
    assert r.json()["count"] == 1
    r = root.get("/v1/security/hardware-keys", params={"space_id": "sp2"})
    assert r.json()["count"] == 0
    # 私钥材料拒绝不回显
    r = root.post("/v1/security/hardware-keys", json={
        "space_id": "sp1", "credential_id": "hk2",
        "public_key_fingerprint": "-----BEGIN " + "PRIVATE KEY-----" + FP})
    assert r.status_code == 422 and "PRIVATE KEY" not in r.text
    # 撤销（跨 Space 撤销无效）
    r = root.post("/v1/security/hardware-keys/revoke", json={
        "space_id": "sp2", "credential_id": "hk1"})
    assert r.json()["revoked"] is False
    r = root.post("/v1/security/hardware-keys/revoke", json={
        "space_id": "sp1", "credential_id": "hk1"})
    assert r.json()["revoked"] is True
    r = root.get("/v1/security/hardware-keys", params={"space_id": "sp1"})
    assert r.json()["count"] == 0


def test_privacy_budget_dp_count(root):
    r = root.get("/v1/security/privacy-budget",
                 params={"space_id": "sp1"})
    assert r.json()["remaining_epsilon"] == 1.0
    assert r.json()["formal_guarantee"] is False
    # 小格抑制不扣预算、不回原始 count 字段
    r = root.post("/v1/security/privacy-budget/count", json={
        "space_id": "sp1", "count": 3, "epsilon": 0.5})
    assert r.json()["released"] is False
    assert r.json()["reason"] == "small_cell"
    assert r.json()["remaining_epsilon"] == 1.0
    assert "count" not in r.json()
    # 正常释放扣预算
    r = root.post("/v1/security/privacy-budget/count", json={
        "space_id": "sp1", "count": 100, "epsilon": 0.6})
    assert r.json()["released"] is True
    assert isinstance(r.json()["noisy_count"], int)
    assert r.json()["remaining_epsilon"] == pytest.approx(0.4)
    # 超支 fail-closed；跨 Space 预算独立
    r = root.post("/v1/security/privacy-budget/count", json={
        "space_id": "sp1", "count": 100, "epsilon": 0.5})
    assert r.json()["released"] is False
    assert r.json()["reason"] == "budget_exceeded"
    r = root.get("/v1/security/privacy-budget",
                 params={"space_id": "sp2"})
    assert r.json()["remaining_epsilon"] == 1.0


def test_tiered_rate_limit(root):
    r = root.get("/v1/security/rate-limit/tiers",
                 params={"space_id": "sp1"})
    assert r.json()["tiers"]["strict"] == {"limit": 10, "window": 60}
    assert r.json()["distributed"] is False
    assert r.json()["resets_on_restart"] is True
    body = {"space_id": "sp1", "bot_id": "bot1", "tier": "strict",
            "tool": "t1"}
    for _ in range(10):
        r = root.post("/v1/security/rate-limit/check", json=body)
        assert r.json()["allowed"] is True
    r = root.post("/v1/security/rate-limit/check", json=body)
    assert r.json()["allowed"] is False
    assert r.json()["reason"] == "rate_limited"
    # 跨 Space 独立
    r = root.post("/v1/security/rate-limit/check",
                  json={**body, "space_id": "sp2"})
    assert r.json()["allowed"] is True
    # 未知 tier 422
    r = root.post("/v1/security/rate-limit/check",
                  json={**body, "tier": "nope"})
    assert r.status_code == 422


def test_negative_space_and_shape(root):
    # 假 Space 全端点 404
    assert root.get("/v1/security/sessions",
                    params={"space_id": "nope"}).status_code == 404
    assert root.post("/v1/security/sessions", json={
        "space_id": "nope", "subject": "x"}).status_code == 404
    assert root.post("/v1/security/privacy-budget/count", json={
        "space_id": "nope", "count": 100,
        "epsilon": 0.1}).status_code == 404
    assert root.post("/v1/security/rate-limit/check", json={
        "space_id": "nope", "bot_id": "b", "tier": "strict",
        "tool": "t"}).status_code == 404
    # 缺 space_id 422
    assert root.post("/v1/security/sessions",
                     json={"subject": "x"}).status_code == 422
    assert root.get("/v1/security/hardware-keys").status_code == 422
    # 未知 assess kind 仍 422（白名单不变）
    assert root.post("/v1/security/assess", json={
        "kind": "nope", "payload": {}}).status_code == 422


def test_state_persistence_restore(monkeypatch, tmp_path):
    path = tmp_path / "security-cluster-state.json"
    state = security_cluster._Security6State(path=path)
    sid = state.sessions.create("sp1", "alice")
    state.hardware_keys.register("sp1", "hk1", FP, "k")
    assert state.privacy.spend("sp1", 0.25)
    from src.security.data_protection20 import audit_chain_append
    state.audit_chains["sp1"] = audit_chain_append(
        [], {"space_id": "sp1", "event_type": "boot"})
    state.save()
    raw = json.loads(path.read_text())
    assert sid not in path.read_text()
    restored = security_cluster._Security6State(path=path)
    assert restored.sessions.validate("sp1", sid) is True
    assert restored.sessions.validate("sp2", sid) is False
    assert len(restored.hardware_keys.list("sp1")) == 1
    assert restored.privacy.remaining("sp1") == pytest.approx(0.75)
    assert len(restored.audit_chains["sp1"]) == 1
    assert raw["privacy"]["spent"]["sp1"] == 0.25


def test_overview_security6_exposed_not_exposed_empty(root):
    r = root.get("/v1/security/overview")
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["not_exposed"] == []
    assert body["security6"]["exposed"] == [
        "session_registry", "hmac_sign_verify", "audit_chain_append",
        "hardware_key_registry", "privacy_budget_dp",
        "tiered_rate_limiter"]
    assert body["security6"]["rate_limit_scope"] == "gateway_process"
