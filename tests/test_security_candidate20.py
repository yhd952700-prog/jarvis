"""安全20候选真集成测试（2026-12-23）。

覆盖18项新推进（数据脱敏/最小权限审计已在安全5完成不重复）：
生物识别/硬件密钥/零信任/行为风控/隐私计算/密钥轮换/SSO/MFA/
入侵检测/漏洞扫描/依赖供应链/签名验证/安全沙箱/防篡改审计日志/
异常登录告警/会话管理/限流/反爬。零新依赖、Space隔离、fail-closed、
绝不存明文凭据/生物模板/私钥。
"""
from __future__ import annotations

import hashlib
import hmac as hmac_mod

import pytest

from src.security.data_protection20 import (
    PrivacyBudget,
    audit_chain_append,
    audit_chain_verify,
    dp_count,
    key_rotation_plan,
    verify_digest,
    verify_hmac_signature,
)
from src.security.identity20 import (
    HardwareKeyRegistry,
    SessionRegistry,
    anomaly_login_alerts,
    assess_mfa_posture,
    assess_session_policy,
    behavior_risk,
    biometric_unlock_policy,
    sso_gate,
    zero_trust_check,
)
from src.security.platform20 import (
    TieredRateLimiter,
    fetch_decision,
    intrusion_detection,
    parse_robots,
    public_surface_headers,
    sandbox_policy_check,
)
from src.security.supply_chain20 import (
    audit_lockfile,
    parse_vuln_report,
    sbom_check,
)

NOW = 1_700_000_000.0


# ---------------------------------------------------------------- 生物识别
def test_biometric_os_only_no_template():
    ok = biometric_unlock_policy(
        {"authenticator": "os_platform", "user_verification": True,
         "purpose": "sensitive_action"})
    assert ok["allowed"] is True and ok["template_stored"] is False
    for bad in (
        {"authenticator": "os_platform", "user_verification": True,
         "template": "face-bytes"},
        {"authenticator": "custom_face_db", "user_verification": True},
        {"authenticator": "os_platform", "user_verification": False},
        {},
        None,
    ):
        assert biometric_unlock_policy(bad)["allowed"] is False


# ---------------------------------------------------------------- 硬件密钥
def test_hardware_key_registry_space_isolated_no_private():
    reg = HardwareKeyRegistry()
    reg.register("sp-a", "cred-1", "ab" * 32, "yubikey")
    assert [k["credential_id"] for k in reg.list("sp-a")] == ["cred-1"]
    assert reg.list("sp-b") == []
    assert reg.revoke("sp-b", "cred-1") is False
    assert reg.revoke("sp-a", "cred-1") is True
    with pytest.raises(ValueError):
        reg.register("sp-a", "cred-2", "-----BEGIN " + "PRIVATE KEY-----", "x")
    with pytest.raises(ValueError):
        reg.register("", "cred-3", "cd" * 32, "x")


# ---------------------------------------------------------------- 零信任
def test_zero_trust_default_deny():
    good = {"authenticated": True, "space_id": "sp-a",
            "request_space_id": "sp-a", "token_age_seconds": 60,
            "permission_checked": True}
    assert zero_trust_check(good)["allowed"] is True
    for bad in ({}, None, {**good, "request_space_id": "sp-b"},
                {**good, "token_age_seconds": 99999},
                {**good, "permission_checked": False},
                {**good, "authenticated": False}):
        assert zero_trust_check(bad)["allowed"] is False


# ---------------------------------------------------------------- 行为风控/异常登录
def _login(ts, ok=True, device="d1", country="US", space="sp-a"):
    return {"ts": ts, "kind": "login", "success": ok, "device_id": device,
            "country": country, "space_id": space}


def test_behavior_risk_and_anomaly_login():
    events = [_login(NOW + i * 30, ok=False) for i in range(6)]
    events.append(_login(NOW + 3600, device="new-dev", country="DE"))
    events.append(_login(NOW, ok=False, space="sp-b"))
    r = behavior_risk(events, space_id="sp-a")
    assert r["level"] in ("high", "critical")
    assert "failure_burst" in r["signals"]
    assert r["external_send"] is False
    alerts = anomaly_login_alerts(events, space_id="sp-a")
    kinds = {a["kind"] for a in alerts}
    assert "failure_burst" in kinds and "new_device" in kinds
    assert all(a["space_id"] == "sp-a" for a in alerts)
    assert behavior_risk([], space_id="sp-a")["level"] == "low"
    assert behavior_risk(None, space_id="")["level"] == "critical"


# ---------------------------------------------------------------- 隐私计算
def test_privacy_budget_and_dp_count():
    budget = PrivacyBudget(total_epsilon=1.0)
    out = dp_count(100, epsilon=0.5, budget=budget, space_id="sp-a", seed=7)
    assert out["released"] is True and out["noisy_count"] is not None
    assert budget.remaining("sp-a") == pytest.approx(0.5)
    assert budget.remaining("sp-b") == pytest.approx(1.0)
    small = dp_count(3, epsilon=0.1, budget=budget, space_id="sp-a", seed=7)
    assert small["released"] is False and small["reason"] == "small_cell"
    over = dp_count(100, epsilon=0.9, budget=budget, space_id="sp-a", seed=7)
    assert over["released"] is False and over["reason"] == "budget_exceeded"


# ---------------------------------------------------------------- 密钥轮换
def test_key_rotation_plan_metadata_only():
    keys = [
        {"key_id": "k1", "space_id": "sp-a", "created_at": NOW - 100 * 86400,
         "ttl_days": 90, "kind": "api"},
        {"key_id": "k2", "space_id": "sp-a", "created_at": NOW - 10 * 86400,
         "ttl_days": 90, "kind": "api"},
        {"key_id": "k3", "space_id": "sp-b", "created_at": NOW - 200 * 86400,
         "ttl_days": 90, "kind": "api"},
    ]
    plan = key_rotation_plan(keys, space_id="sp-a", now=NOW)
    assert [p["key_id"] for p in plan["due"]] == ["k1"]
    assert plan["due"][0]["steps"][0] == "create_new_key"
    assert "verify_old_key_revoked" in plan["due"][0]["steps"]
    assert plan["values_read"] is False
    with pytest.raises(ValueError):
        key_rotation_plan([{**keys[0], "value": "sk-plaintext"}],
                          space_id="sp-a", now=NOW)


# ---------------------------------------------------------------- SSO / MFA
def test_sso_gate_disabled_by_default():
    assert sso_gate({})["enabled"] is False
    assert sso_gate({"mode": "self_hosted_idp",
                     "hughes_approved": True})["enabled"] is False
    ok = sso_gate({"mode": "oidc_client", "hughes_approved": True,
                   "issuer": "https://idp.example.com", "client_id": "jarvis"})
    assert ok["enabled"] is True and ok["identity_authority"] == "external_idp"
    assert sso_gate({"mode": "oidc_client", "hughes_approved": True,
                     "issuer": "http://idp.example.com",
                     "client_id": "x"})["enabled"] is False


def test_mfa_posture():
    hashed = [hashlib.sha256(b"code1").hexdigest()]
    ok = assess_mfa_posture({"totp_enabled": True, "recovery_code_hashes": hashed,
                             "rate_limited": True})
    assert ok["ready"] is True
    assert assess_mfa_posture({"sms_enabled": True})["ready"] is False
    assert assess_mfa_posture({"totp_enabled": True,
                               "recovery_codes": ["plain"]})["ready"] is False
    assert assess_mfa_posture({})["ready"] is False


# ---------------------------------------------------------------- 会话管理
def test_session_policy_and_registry():
    good = {"idle_timeout_seconds": 1800, "absolute_timeout_seconds": 43200,
            "rotate_on_privilege_change": True, "revoke_on_disable": True,
            "cookie_httponly": True, "cookie_samesite": "Lax"}
    assert assess_session_policy(good)["ready"] is True
    assert assess_session_policy({**good, "idle_timeout_seconds": 999999})["ready"] is False
    reg = SessionRegistry(idle_timeout_seconds=1800,
                          absolute_timeout_seconds=43200)
    sid = reg.create("sp-a", "owner", now=NOW)
    assert reg.validate("sp-a", sid, now=NOW + 60) is True
    assert reg.validate("sp-b", sid, now=NOW + 60) is False
    assert reg.validate("sp-a", sid, now=NOW + 60 + 1801) is False
    sid2 = reg.create("sp-a", "owner", now=NOW)
    assert reg.revoke_all("sp-a", "owner") == 2
    assert reg.validate("sp-a", sid2, now=NOW + 60) is False


# ---------------------------------------------------------------- 入侵检测
def test_intrusion_detection_rules():
    events = [{"ts": NOW + i, "kind": "http", "status": 404,
               "path": f"/probe{i}", "space_id": "sp-a"} for i in range(25)]
    events.append({"ts": NOW, "kind": "http", "status": 200,
                   "path": "/../etc/passwd", "space_id": "sp-a"})
    events.append({"ts": NOW, "kind": "http", "status": 404,
                   "path": "/x", "space_id": "sp-b"})
    alerts = intrusion_detection(events, space_id="sp-a")
    kinds = {a["kind"] for a in alerts}
    assert "path_scan" in kinds and "path_traversal" in kinds
    assert all(a["external_send"] is False for a in alerts)
    assert intrusion_detection([], space_id="sp-a") == []


# ---------------------------------------------------------------- 漏洞扫描/供应链
def test_vuln_report_gate():
    osv = {"results": [{"packages": [{"package": {"name": "foo"},
                                      "vulnerabilities": [
                                          {"id": "GHSA-1", "severity": "CRITICAL",
                                           "fixed": "1.2.3"},
                                          {"id": "GHSA-2", "severity": "LOW"}]}]}]}
    r = parse_vuln_report(osv, source="osv")
    assert r["counts"]["critical"] == 1 and r["gate"] == "fail"
    clean = parse_vuln_report({"results": []}, source="osv")
    assert clean["gate"] == "pass" and clean["total"] == 0
    assert parse_vuln_report(None, source="osv")["gate"] == "fail"
    assert parse_vuln_report({}, source="unknown")["gate"] == "fail"


def test_lockfile_and_sbom_audit():
    text = ("requests==2.32.0 --hash=sha256:" + "a" * 64 + "\n"
            "flask>=3.0\n# comment\n")
    r = audit_lockfile(text)
    assert r["pinned"] == 1 and r["unpinned"] == ["flask"]
    assert r["missing_hash"] == []
    sbom = {"bomFormat": "CycloneDX", "components": [
        {"name": "requests", "version": "2.32.0",
         "licenses": [{"license": {"id": "Apache-2.0"}}]},
        {"name": "mystery"}]}
    s = sbom_check(sbom)
    assert s["components"] == 2 and s["missing_license"] == ["mystery"]
    assert sbom_check(None)["ok"] is False


# ---------------------------------------------------------------- 签名验证
def test_signature_verification_fail_closed():
    data = b"release-manifest"
    digest = hashlib.sha256(data).hexdigest()
    assert verify_digest(data, digest) is True
    assert verify_digest(data, "0" * 64) is False
    assert verify_digest(data, "") is False
    sig = hmac_mod.new(b"test-key-0123456789", data, hashlib.sha256).hexdigest()
    assert verify_hmac_signature(data, sig, b"test-key-0123456789") is True
    assert verify_hmac_signature(data, sig, b"wrong") is False
    assert verify_hmac_signature(data, "", b"test-key-0123456789") is False
    assert verify_hmac_signature(data, sig, b"") is False


# ---------------------------------------------------------------- 安全沙箱
def test_sandbox_default_deny():
    manifest = {"network": "deny", "fs_write": ["workspace"],
                "timeout_seconds": 60, "memory_mb": 512}
    ok = sandbox_policy_check(manifest, {"network": False,
                                         "fs_write": "workspace/out.txt",
                                         "timeout_seconds": 30})
    assert ok["allowed"] is True
    for bad_req in ({"network": True}, {"fs_write": "/etc/passwd"},
                    {"fs_write": "workspace/../../etc/passwd"},
                    {"timeout_seconds": 99999}):
        assert sandbox_policy_check(manifest, bad_req)["allowed"] is False
    assert sandbox_policy_check({}, {})["allowed"] is False
    assert sandbox_policy_check(None, None)["allowed"] is False


# ---------------------------------------------------------------- 防篡改审计日志
def test_audit_hash_chain_tamper_evident():
    chain = []
    chain = audit_chain_append(chain, {"space_id": "sp-a", "action": "approve"})
    chain = audit_chain_append(chain, {"space_id": "sp-a", "action": "send"})
    assert audit_chain_verify(chain)["ok"] is True
    tampered = [dict(chain[0]), dict(chain[1], action="delete")]
    assert audit_chain_verify(tampered)["ok"] is False
    assert audit_chain_verify(chain[1:])["ok"] is False
    assert audit_chain_verify([])["ok"] is True


# ---------------------------------------------------------------- 限流
def test_tiered_rate_limiter_space_scoped():
    limiter = TieredRateLimiter({"tool": {"limit": 2, "window": 60}})
    assert limiter.check("sp-a", "bot1", "tool", "search")["allowed"] is True
    assert limiter.check("sp-a", "bot1", "tool", "search")["allowed"] is True
    assert limiter.check("sp-a", "bot1", "tool", "search")["allowed"] is False
    assert limiter.check("sp-b", "bot1", "tool", "search")["allowed"] is True
    assert limiter.check("sp-a", "bot1", "unknown-tier", "x")["allowed"] is False
    assert limiter.check("", "bot1", "tool", "x")["allowed"] is False


# ---------------------------------------------------------------- 反爬
def test_robots_compliance_and_headers():
    robots = ("User-agent: *\nDisallow: /private/\nCrawl-delay: 5\n\n"
              "User-agent: JarvisBot\nDisallow: /admin/\n")
    rules = parse_robots(robots, "JarvisBot")
    assert rules["crawl_delay"] == 5.0
    assert fetch_decision("https://example.com/public", robots,
                          "JarvisBot")["allowed"] is True
    assert fetch_decision("https://example.com/admin/x", robots,
                          "JarvisBot")["allowed"] is False
    assert fetch_decision("https://example.com/login", "",
                          "JarvisBot")["allowed"] is False
    assert fetch_decision("http://127.0.0.1/admin", "",
                          "JarvisBot")["allowed"] is False
    headers = public_surface_headers()
    assert headers["X-Robots-Tag"] == "noindex, nofollow"
