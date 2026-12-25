"""安全簇6项界面入口守卫（2026-12-24 B片）。

六项（会话注册表/HMAC签名/防篡改审计链/硬件钥匙账本/隐私
计算/分级限流）有真入口，经 JarvisAdapter 调 /v1/security/*
（契约 candidate-security6/gateway-contract.md，A片初版）；
未连接诚实空态无假数据；撤销类危险色+确认；不新增一级入口；
密钥明文/session_id 不回显口径写死在文案与详情处理里。
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HTML = (ROOT / "ui2-clean/index.html").read_text(encoding="utf-8")

ADAPTER_METHODS = (
    "securitySessionsList", "securitySessionCreate",
    "securitySessionValidate", "securitySessionRevokeAll",
    "securityHmacSign", "securityHmacVerify",
    "securityAuditChainList", "securityAuditChainAppend",
    "securityHardwareKeysList", "securityHardwareKeyRegister",
    "securityHardwareKeyRevoke", "securityPrivacyBudget",
    "securityPrivacyCount", "securityRateLimitTiers",
    "securityRateLimitCheck",
)

SECTIONS = (
    "会话注册表（服务端只存哈希，可即时撤销）",
    "HMAC 签名（密钥只按名从保险库取，不回显、页面不传密钥）",
    "防篡改审计链（候选链面，非运行时审计权威，无异地副本）",
    "硬件钥匙账本（只存公钥指纹，非真 WebAuthn 仪式）",
    "隐私计算（差分隐私预算，小格抑制，不冒充形式化保证）",
    "分级限流（网关进程内令牌桶，重启清零，非分布式限流）",
)


def test_adapter_methods_exported_and_called():
    for method in ADAPTER_METHODS:
        assert f"{method}: {method}" in HTML, method
        assert f"A.{method}" in HTML, method


def test_routes_match_gateway_contract():
    for call in (
            'sec6Get("/sessions", spaceId)',
            'sec6Post("/sessions", spaceId,',
            'sec6Post("/sessions/validate", spaceId,',
            'sec6Post("/sessions/revoke-all", spaceId,',
            'sec6Post("/hmac/sign", spaceId,',
            'sec6Post("/hmac/verify", spaceId,',
            'sec6Get("/audit-chain", spaceId)',
            'sec6Post("/audit-chain/append", spaceId, body)',
            'sec6Get("/hardware-keys", spaceId)',
            'sec6Post("/hardware-keys", spaceId, body)',
            'sec6Post("/hardware-keys/revoke", spaceId,',
            'sec6Get("/privacy-budget", spaceId)',
            'sec6Post("/privacy-budget/count", spaceId,',
            'sec6Get("/rate-limit/tiers", spaceId)',
            'sec6Post("/rate-limit/check", spaceId,',
            'request("/v1/security" + path',
    ):
        assert call in HTML, call
    # 契约字段逐字
    for field in ("subject:", "session_id:", "key_name:", "data:",
                  "signature_hex:", "event_type:", "actor:",
                  "credential_id:", "public_key_fingerprint:",
                  "label:", "count: Number(count)",
                  "epsilon: Number(epsilon)", "bot_id:", "tier:",
                  "tool:", "b.space_id = needId(spaceId"):
        assert field in HTML, field
    # 响应键按契约读
    for key in ("d.sessions", "d.active_count", "d.session_id",
                "d.revoked_count", "d.signature_hex", "d.records",
                "d.verify", "d.keys", "d.remaining_epsilon",
                "d.released", "d.allowed"):
        assert key in HTML, key


def test_six_sections_mounted_no_new_top_entry():
    for label in SECTIONS:
        assert label in HTML, label
    assert "安全工具（当前空间，Owner 专属）" in HTML
    assert "frag.appendChild(securityBody())" in HTML
    for menu in ('"工作"', '"组织架构"', '"连接模型"', '"设置"'):
        assert menu in HTML, menu


def test_honest_unconnected_no_fake_data():
    assert "还没连接后端，下面是入口登记面，未读取、不显示假数据。" in HTML
    assert 'f16Run("sec6"' in HTML
    assert "后端入口还没接通（HTTP" in HTML
    # 诚实边界文案
    for note in ("非真 WebAuthn 仪式", "不冒充形式化保证",
                 "重启清零，非分布式限流", "原始计数不回显",
                 "不区分存在性", "只显示这一次"):
        assert note in HTML, note
    # 不冒充数字签名证书
    assert "数字签名证书" not in HTML


def test_danger_actions_color_and_confirm():
    assert 'b.className="chip chip-danger"' in HTML
    assert 'sec6DangerBtn("sec6-session-revoke-all"' in HTML
    assert 'sec6DangerBtn("sec6-hw-revoke"' in HTML
    assert 'confirm("撤销该主体在当前空间的全部会话？' in HTML
    assert 'confirm("撤销这把硬件钥匙？' in HTML


def test_secret_never_sent_or_echoed_in_detail():
    # 页面不传密钥明文：无 key/secret 字段进请求体
    for bad in ("key:officeVal", "secret:officeVal",
                "private_key:officeVal", "password:officeVal"):
        assert bad not in HTML, bad
    # 建会话详情不展开 session_id（只走一次性显示行）
    assert "sc.createdSession=d.session_id" in HTML
    assert "session_id:d.session_id" not in HTML


def test_touch_target_token_44():
    assert "--ctl:44px" in HTML
    assert "min-height:var(--ctl)" in HTML
