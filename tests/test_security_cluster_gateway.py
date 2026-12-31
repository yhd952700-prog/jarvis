"""安全簇网关+Adapter+UI 真接回归（2026-12-23）。

覆盖：Owner 门、Space 负测（假 Space 404 / 空间型判定缺 space 422 /
跨 Space 事件过滤）、凭据不回显、uploaded 恒 False、判定白名单
fail-closed、Adapter/UI 静态真接（无假入口）。
"""
from __future__ import annotations

import hashlib
import time
from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from src.gateway import security_cluster
from src.gateway.ai_management import GoalViewer

ROOT = Path(__file__).resolve().parents[1]
SECRET = "sk-live-should-never-echo-123456"


class FakeStore:
    backend_name = "fake"
    is_production_safe = True

    def health(self):
        return True

    def list_metadata(self, space_id=None):
        rows = [
            {"name": "a-key", "ownership": {"scope": "space",
                                            "isolated": True,
                                            "space_id": "sp1"}},
            {"name": "b-key", "ownership": {"scope": "space",
                                            "isolated": True,
                                            "space_id": "sp2"}},
            {"name": "legacy", "ownership": {"scope": "global_legacy",
                                             "isolated": False}},
        ]
        if isinstance(space_id, str) and space_id:
            return [r for r in rows
                    if r["ownership"].get("space_id") in (None, space_id)]
        return rows


class FakePermService:
    def list_agent_permissions(self, agent_ids=None):
        rows = [
            {"agent_id": "bot1", "mode": "all_open", "expires_at": None,
             "grants": {"fs": {"delete": "granted"}}, "paused": False,
             "expired": False, "granted_at": "2020-01-01T00:00:00Z"},
            {"agent_id": "bot2", "mode": "ask", "expires_at": None,
             "grants": {}, "paused": False, "expired": False},
        ]
        if agent_ids is not None:
            rows = [r for r in rows if r["agent_id"] in set(agent_ids)]
        return rows

    def list_audit(self, agent_id, limit):
        return [{"kind": "grant"}, {"kind": "grant"}, {"kind": "revoke"}]


def _client(viewer, monkeypatch):
    monkeypatch.setattr(security_cluster, "_get_vault_store",
                        lambda: FakeStore())
    monkeypatch.setattr(security_cluster, "_get_permission_service",
                        lambda: FakePermService())
    monkeypatch.setattr(
        security_cluster, "_backup_status",
        lambda: {"latest": {"timestamp": time.time() - 3600,
                            "encrypted": True}})
    monkeypatch.setattr(
        security_cluster, "_space_agent_ids",
        lambda space_id: {"sp1": ["bot1"]}.get(space_id))
    app = FastAPI()
    app.include_router(
        security_cluster.build_router(viewer_dependency=lambda: viewer))
    return TestClient(app, raise_server_exceptions=False)


@pytest.fixture()
def root(monkeypatch):
    return _client(GoalViewer(principal="root1", subtree=("root1",),
                              is_root=True), monkeypatch)


@pytest.fixture()
def member(monkeypatch):
    return _client(GoalViewer(principal="child", subtree=("child",),
                              is_root=False), monkeypatch)


def test_overview_owner_only_and_honest(root, member):
    assert member.get("/v1/security/overview").status_code == 403
    r = root.get("/v1/security/overview")
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["vault"]["values_read"] is False
    assert body["vault"]["summary"]["entries"] == 3
    assert body["permission_audit"]["read_only"] is True
    assert body["permission_audit"]["summary"]["high"] == 1
    assert body["dr_readiness"]["offsite"]["uploaded"] is False
    assert body["dr_readiness"]["offsite"]["action"] == \
        "hughes_approval_required"
    # 2026-12-24 安全簇6项接通：not_exposed 清空，security6.exposed 登记
    assert body["not_exposed"] == []
    assert "hardware_key_registry" in body["security6"]["exposed"]
    assert len(body["security6"]["exposed"]) == 6
    assert SECRET not in r.text


def test_space_scoped_vault_and_permission(root):
    r = root.get("/v1/security/vault-posture", params={"space_id": "sp1"})
    assert r.status_code == 200, r.text
    names = [e["name"] for e in r.json()["entries"]]
    assert "a-key" in names and "b-key" not in names  # 跨 Space 不可见
    # 假 Space 中性 404，不借 legacy 全局可见绕过
    assert root.get("/v1/security/vault-posture",
                    params={"space_id": "nope"}).status_code == 404
    assert root.get("/v1/security/permission-audit",
                    params={"space_id": "nope"}).status_code == 404
    r = root.get("/v1/security/permission-audit",
                 params={"space_id": "sp1"})
    assert [a["agent_id"] for a in r.json()["agents"]] == ["bot1"]


def test_phishing_no_credential_echo(root, member):
    assert member.post("/v1/security/phishing/check",
                       json={"url": "https://example.com"}
                       ).status_code == 403
    r = root.post("/v1/security/phishing/check", json={
        "url": f"https://user:{SECRET}@paypa1.example.net/login"
               f"?password={SECRET}"})
    assert r.status_code == 200, r.text
    assert r.json()["url"]["verdict"] == "block"
    assert SECRET not in r.text and "user:" not in r.text
    assert root.post("/v1/security/phishing/check",
                     json={}).status_code == 422


def test_pii_redaction_no_original_echo(root):
    phone = "13800138000"
    r = root.post("/v1/security/redaction/pii",
                  json={"text": f"联系电话 {phone} 请回电"})
    assert r.status_code == 200, r.text
    assert phone not in r.text
    assert r.json()["counts"]
    assert root.post("/v1/security/redaction/pii",
                     json={"text": ""}).status_code == 422


def test_assess_whitelist_and_space_fail_closed(root):
    # 未知 kind 拒绝，不假接
    assert root.post("/v1/security/assess",
                     json={"kind": "nope", "payload": {}}).status_code == 422
    # 空间型判定缺 space_id -> 422
    assert root.post("/v1/security/assess", json={
        "kind": "anomaly_login", "payload": {"events": []}}
    ).status_code == 422
    # 假 Space -> 404
    assert root.post("/v1/security/assess", json={
        "kind": "anomaly_login", "space_id": "nope",
        "payload": {"events": []}}).status_code == 404
    # 跨 Space 事件被过滤：sp2 的失败突发不进 sp1 告警
    evs = [{"kind": "login", "space_id": "sp2", "ts": 1000 + i,
            "success": False, "device_id": "d1"} for i in range(6)]
    r = root.post("/v1/security/assess", json={
        "kind": "anomaly_login", "space_id": "sp1",
        "payload": {"events": evs}})
    assert r.status_code == 200 and r.json()["result"] == []
    # 密钥轮换明文字段拒绝且不回显
    r = root.post("/v1/security/assess", json={
        "kind": "key_rotation", "space_id": "sp1",
        "payload": {"keys": [{"key_id": "k1", "space_id": "sp1",
                              "value": SECRET}]}})
    assert r.status_code == 422 and SECRET not in r.text


def test_assess_identity_platform_supply(root):
    cases = [
        ("biometric", {"authenticator": "os_platform",
                       "user_verification": True}, "allowed", True),
        ("zero_trust", {"authenticated": True, "space_id": "sp1",
                        "request_space_id": "sp2",
                        "token_age_seconds": 10,
                        "permission_checked": True}, "allowed", False),
        ("sso", {}, "enabled", False),
        ("mfa", {"sms_enabled": True}, "ready", False),
        ("session_policy", {}, "ready", False),
        ("sandbox", {"manifest": {"network": "deny",
                                  "timeout_seconds": 60,
                                  "memory_mb": 256},
                     "request": {"network": True}}, "allowed", False),
        ("fetch_decision", {"url": "https://example.com/login",
                            "robots_text": ""}, "allowed", False),
        ("public_headers", {}, "X-Robots-Tag", "noindex, nofollow"),
        ("lockfile", {"text": "requests>=2\n"}, "ok", False),
        ("sbom", {"sbom": {"bomFormat": "CycloneDX",
                           "components": [{"name": "x"}]}}, "ok", False),
        ("vuln_report", {"source": "osv", "report": {"results": []}},
         "gate", "pass"),
        ("audit_chain_verify", {"chain": []}, "ok", True),
    ]
    for kind, payload, key, want in cases:
        r = root.post("/v1/security/assess",
                      json={"kind": kind, "payload": payload})
        assert r.status_code == 200, (kind, r.text)
        assert r.json()["result"][key] == want, kind
    digest = hashlib.sha256(b"hello").hexdigest()
    r = root.post("/v1/security/assess", json={
        "kind": "verify_digest",
        "payload": {"data": "hello", "expected_sha256": digest}})
    assert r.json()["result"] == {"ok": True}


def test_adapter_and_ui_wired_no_fake_entry():
    html = (ROOT / "ui2-clean" / "index.html").read_text(encoding="utf-8")
    for method in ("securityOverview", "securityPhishingCheck",
                   "securityRedactPii", "securityAssess"):
        assert method in html, method
    assert "/v1/security/overview" in html
    assert "/v1/security/phishing/check" in html
    assert "/v1/security/redaction/pii" in html
    assert "/v1/security/assess" in html
    island = (ROOT / "frontend" / "src" / "workbench"
              / "settings-island.tsx").read_text(encoding="utf-8")
    assert "安全簇" in island
    assert "security-overview" in island
    # 不新增一级入口：菜单四项不变（静态锚，gate 另行双门）
    assert "工作" in html and "组织架构" in html
