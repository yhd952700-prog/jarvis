"""双引擎第六批分片A：Rakazo account 邮箱/域名纯核真移植 TS 唯一权威。

钉住：邮箱 typo 建议/允许域名规范化/整域匹配/成员邮箱与域名
校验聚合只在 TS 核心（sidecar/src/account-email.ts，Rakazo
Apache-2.0 @1cf4ae3 packages/core/src/account/）；Python
email_typo/organization_domains/email_policy 判定删旧只留
flag/适配/未知形状；IPC account.email 信封与 params Space
不一致拒、payload 跨 Space 认领拒、unbound 只走 global_legacy
桶；核心不可用时 checked=False/matches=None 如实未知、无回落、
绝不伪造判定。
"""

from __future__ import annotations

import shutil
from pathlib import Path

import pytest

from src.dual_engine.account_email import (
    GLOBAL_SPACE,
    AccountEmailClient,
    AccountEmailRefusalError,
    oneshot_client,
)
from src.dual_engine.computer import MissingSpaceError, SidecarUnavailableError

pytestmark = pytest.mark.skipif(
    shutil.which("node") is None, reason="node required"
)

ROOT = Path(__file__).resolve().parents[1]


def test_oneshot_check_and_cross_space_refused():
    client = oneshot_client()
    result = client.call("check_member_email", "sp1", {
        "space_id": "sp1",
        "email": "ada@gmial.com",
        "allowed_domains": ["@Example.COM"],
    })
    assert result["suggestion"] == "ada@gmail.com"
    assert result["email_typo_checked"] is True
    assert result["allowed_domains"] == ["example.com"]
    assert result["organization_domains_checked"] is True
    assert result["matches_allowed_domains"] is False
    with pytest.raises(AccountEmailRefusalError) as excinfo:
        client.call("check_member_email", "sp2", {
            "space_id": "sp1",
            "email": "ada@example.com",
            "allowed_domains": [],
        })
    assert excinfo.value.reason == "space_mismatch"
    with pytest.raises(MissingSpaceError):
        client.call("check_member_email", "", {
            "email": "ada@example.com", "allowed_domains": []})


def test_unbound_call_under_global_legacy_bucket():
    client = oneshot_client()
    result = client.call("normalize_allowed_domain", GLOBAL_SPACE, {
        "space_id": "", "domain": "@Example.COM"})
    assert result["domain"] == "example.com"
    verdict = client.call("validate_allowed_domains", GLOBAL_SPACE, {
        "space_id": "", "domains": ["example.com", "*.bad.com"]})
    assert verdict["checked"] is True
    assert verdict["allowed_domains"] == ["example.com"]
    assert verdict["invalid_domains"] == ["*.bad.com"]
    assert verdict["valid"] is False


def test_max_domains_contract_mirror_pinned_to_ts_core():
    from src.integrations.rakazo.organization_domains import (
        MAX_ORGANIZATION_ALLOWED_DOMAINS,
    )

    verdict = oneshot_client().call(
        "validate_allowed_domains", GLOBAL_SPACE,
        {"space_id": "", "domains": []})
    assert verdict["max_allowed_domains"] == MAX_ORGANIZATION_ALLOWED_DOMAINS


def test_transport_failure_fail_closed_no_fabricated_verdict():
    def dead_transport(request):
        raise OSError("sidecar down")

    client = AccountEmailClient(dead_transport)
    with pytest.raises(SidecarUnavailableError):
        client.call("check_member_email", "sp1", {
            "email": "ada@example.com", "allowed_domains": []})


def test_email_policy_core_down_reports_honest_unknown(monkeypatch):
    from src.company_space import email_policy

    def boom(*a, **k):
        raise RuntimeError("core exploded")

    monkeypatch.setattr(email_policy, "_core_client", boom)
    out = email_policy.check_member_email(
        "ada@gmial.com", ["example.com"], space_id="sp1")
    assert out["suggestion"] is None
    assert out["email_typo_checked"] is False
    assert out["organization_domains_checked"] is False
    assert out["matches_allowed_domains"] is None
    domains = email_policy.validate_allowed_domains(
        ["example.com"], space_id="sp1")
    assert domains["checked"] is False
    assert domains["valid"] is False


def test_python_judgement_deleted_no_second_truth():
    # The decision tables/regex/distance live only in the TS core.
    for rel in (
        "src/integrations/rakazo/email_typo.py",
        "src/integrations/rakazo/organization_domains.py",
        "src/company_space/email_policy.py",
    ):
        text = (ROOT / rel).read_text(encoding="utf-8")
        for marker in (
            "KNOWN_DOMAINS", "COM_TYPOS", "_edit_distance",
            "messaging.invalid", "[a-z0-9-]{0,61}",
        ):
            assert marker not in text, (rel, marker)
    ts = (ROOT / "sidecar/src/account-email.ts").read_text(encoding="utf-8")
    assert "KNOWN_DOMAINS" in ts
    assert "1cf4ae3349e602973d8212eb30edb941a26698b3" in ts
