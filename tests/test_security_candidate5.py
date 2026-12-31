"""安全组5项候选真集成测试（2026-12-23）。

覆盖：钓鱼 URL/文本确定性识别（fail-closed）、权限审计只读报表、
脱敏补面（电话/身份证校验位/银行卡 Luhn/结构化）、保险库只读姿态
（元数据、跨 Space 不可见、绝不读值）、异地灾备就绪评估（只登记
触发、绝不上云）。全部零新依赖、纯本地确定性逻辑。
"""
from __future__ import annotations

import copy

import pytest

from src.backup.dr_readiness import assess_dr_readiness
from src.common.redaction import (
    pii_violations,
    redact_pii_obj,
    redact_pii_text,
    redact_pii_with_report,
)
from src.security.permission_audit import build_permission_audit
from src.security.phishing import assess_text, assess_url
from src.security.secret_store import InMemorySecretStore
from src.security.vault_posture import vault_posture


# ---------------------------------------------------------------- 钓鱼 URL
def test_phishing_known_domain_allows():
    r = assess_url("https://www.paypal.com/account", known_domains=["paypal.com"])
    assert r["verdict"] == "allow"
    assert r["host"] == "www.paypal.com"


def test_phishing_lookalike_brand_blocks():
    for url in (
        "https://paypa1.com/login",
        "https://paypal-secure-login.example.com/verify",
        "https://secure.paypal.com.evil.example.net/",
    ):
        r = assess_url(url)
        assert r["verdict"] == "block", url
        assert r["reasons"], url


def test_phishing_ip_userinfo_punycode_warn_or_block():
    assert assess_url("http://192.0.2.10/login")["verdict"] in ("warn", "block")
    assert assess_url("https://paypal.com@evil.example.net/")["verdict"] == "block"
    assert assess_url("https://xn--pypal-4ve.example.com/")["verdict"] in (
        "warn", "block")


def test_phishing_fail_closed_on_bad_input():
    for bad in ("", "not a url", "javascript:alert(1)", "data:text/html,x",
                "file:///etc/passwd", "https://", None, 42):
        r = assess_url(bad)  # type: ignore[arg-type]
        assert r["verdict"] == "block", bad


def test_phishing_shortener_and_credential_query_warn():
    assert assess_url("https://bit.ly/abc123")["verdict"] == "warn"
    r = assess_url("https://example.com/reset?token=abc123456")
    assert r["verdict"] in ("warn", "block")
    assert "abc123456" not in str(r)  # 报告绝不回显凭据值


def test_phishing_text_urgency_credential_and_sender_mismatch():
    text = ("URGENT: your account will be suspended. Verify your password "
            "now at https://paypa1.example.net/login")
    r = assess_text(text, sender_domain="paypal.com")
    assert r["verdict"] == "block"
    assert r["urls"] and r["urls"][0]["verdict"] == "block"


def test_phishing_text_benign_allows():
    r = assess_text("会议改到明天下午三点，材料在 https://example.com/doc")
    assert r["verdict"] == "allow"
    assert assess_text("")["verdict"] == "allow"


# ------------------------------------------------------------ 权限审计只读
class _FakeService:
    def __init__(self, agents, audit):
        self._agents = agents
        self._audit = audit
        self.calls = []

    def list_agent_permissions(self, agent_ids=None):
        self.calls.append("list_agent_permissions")
        rows = copy.deepcopy(self._agents)
        if agent_ids is not None:
            keep = {str(a) for a in agent_ids}
            rows = [r for r in rows if str(r["agent_id"]) in keep]
        return rows

    def list_audit(self, agent_id=None, limit=100):
        self.calls.append("list_audit")
        return copy.deepcopy(self._audit)

    def set_agent_permission(self, *a, **k):  # pragma: no cover - 负测哨兵
        raise AssertionError("审计报表绝不写权限")

    def revoke_all(self, *a, **k):  # pragma: no cover
        raise AssertionError("审计报表绝不撤销")


def _agent(agent_id, mode, grants, **kw):
    base = {"agent_id": agent_id, "mode": mode, "grants": grants,
            "paused": False, "expires_at": None, "expired": False,
            "granted_at": "2026-12-20T00:00:00+00:00",
            "counts": {"granted": 1, "available": 2, "total": 2}}
    base.update(kw)
    return base


def test_permission_audit_flags_risky_and_all_open_readonly():
    svc = _FakeService(
        [
            _agent("bot-a", "all_open",
                   {"filesystem": {"read": "granted", "delete": "granted"}}),
            _agent("bot-b", "custom",
                   {"filesystem": {"read": "granted", "delete": "denied"}},
                   expires_at="2027-01-01T00:00:00+00:00"),
            _agent("bot-c", "custom",
                   {"development": {"deploy": "granted"}},
                   expired=True, expires_at="2026-01-01T00:00:00+00:00"),
        ],
        [{"agent_id": "bot-a", "kind": "permission_set",
          "ts": "2026-12-20T00:00:00+00:00", "detail": {"mode": "all_open"}}],
    )
    before = copy.deepcopy(svc._agents)
    report = build_permission_audit(svc, now="2026-12-23T00:00:00+00:00")
    assert svc._agents == before  # 只读：源数据未被改
    assert set(svc.calls) <= {"list_agent_permissions", "list_audit"}
    kinds = {(f["agent_id"], f["kind"]) for f in report["findings"]}
    assert ("bot-a", "all_open_no_expiry") in kinds
    assert ("bot-a", "risky_grant") in kinds
    assert ("bot-c", "expired_binding") in kinds
    assert report["summary"]["agents"] == 3
    assert report["summary"]["audit_events"] == 1
    assert report["read_only"] is True


def test_permission_audit_space_filter_and_bad_service_fail_closed():
    svc = _FakeService([_agent("bot-a", "custom", {})], [])
    report = build_permission_audit(svc, agent_ids=["bot-a", "bot-x"])
    assert [a["agent_id"] for a in report["agents"]] == ["bot-a"]
    with pytest.raises(ValueError):
        build_permission_audit(object())


# ---------------------------------------------------------------- 脱敏补面
def test_pii_phone_id_bank_masked_with_checksums():
    # 11010519491231002X 为公开示例身份证（校验位正确）；卡号为 Luhn 示例。
    text = ("电话 13812345678，身份证 11010519491231002X，"
            "卡 4242 4242 4242 4242，邮箱 a@example.com")
    out, counts = redact_pii_with_report(text)
    assert "13812345678" not in out
    assert "11010519491231002X" not in out
    assert "4242 4242 4242 4242" not in out
    assert "a@example.com" not in out
    assert counts["phone"] == 1
    assert counts["id_card"] == 1
    assert counts["bank_card"] == 1
    assert pii_violations(out) == []


def test_pii_invalid_checksum_not_masked_as_id_or_card():
    # 校验位错误的 18 位串与 Luhn 不过的 16 位串不冒充证件/银行卡脱敏，
    # 避免误伤订单号；但 pii_violations 也不报这两类。
    text = "订单 110105194912310021 编号 4242424242424241"
    out = redact_pii_text(text)
    assert "110105194912310021" in out
    assert pii_violations(text) == []


def test_pii_obj_recursive_and_key_based():
    obj = {"phone": "13812345678", "nested": [{"note": "call 13987654321"}],
           "count": 3}
    out = redact_pii_obj(obj)
    assert "13812345678" not in str(out)
    assert "13987654321" not in str(out)
    assert out["count"] == 3
    assert obj["phone"] == "13812345678"  # 不改原对象


# ------------------------------------------------------------ 保险库姿态
def test_vault_posture_metadata_only_and_space_isolation():
    store = InMemorySecretStore()
    store.set("legacy-key", "secret-value-1")
    store.set("space-key", "secret-value-2",
              ownership={"space_id": "space-a"})
    report = vault_posture(store, space_id="space-b")
    assert "secret-value" not in str(report)
    names = {e["name"] for e in report["entries"]}
    assert "space-key" not in names  # 跨 Space 不可见
    assert "legacy-key" in names
    assert report["summary"]["global_legacy"] == 1
    assert report["values_read"] is False


# ---------------------------------------------------------------- 灾备就绪
def test_dr_readiness_no_backup_and_offsite_trigger_only():
    r = assess_dr_readiness({"latest": None, "backup_count": 0},
                            now=1_800_000_000.0)
    assert r["ready"] is False
    kinds = {f["kind"] for f in r["findings"]}
    assert "no_local_backup" in kinds
    assert "offsite_not_configured" in kinds
    assert r["offsite"]["action"] == "hughes_approval_required"
    assert r["offsite"]["uploaded"] is False


def test_dr_readiness_fresh_encrypted_backup_still_needs_offsite_approval():
    now = 1_800_000_000.0
    status = {"backup_count": 3,
              "latest": {"timestamp": now - 3600, "encrypted": True}}
    r = assess_dr_readiness(status, now=now, restore_drill_ok=True)
    kinds = {f["kind"] for f in r["findings"]}
    assert "stale_backup" not in kinds
    assert "no_local_backup" not in kinds
    assert r["local_ready"] is True
    assert r["ready"] is False  # 异地未批之前不冒充完整灾备
    stale = assess_dr_readiness(
        {"backup_count": 1,
         "latest": {"timestamp": now - 72 * 3600, "encrypted": False}},
        now=now)
    sk = {f["kind"] for f in stale["findings"]}
    assert "stale_backup" in sk and "unencrypted_backup" in sk
    assert "restore_drill_unverified" in sk
