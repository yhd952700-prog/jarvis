"""适配器 webhook 验签硬化（sup-gates 登记 → next-adapter-verify 修复）。

已挂载的 Slack 已硬化：验签遇 None / bytes / 非 ASCII 签名返回 False
而不是抛 TypeError（tests/test_fullaccept_stability.py）。其余 11 个
带 ``verify_webhook*`` 的未挂载适配器已按同一模式硬化（isinstance
守卫 + 按字节 compare_digest，常量时间比较不变）：正例 True、错签
False、None/bytes/非 ASCII/空签名一律 False 不抛异常。适配器仍未
挂载到网关路由——本轮只硬化，不挂载。

文件后半是全仓同类 verify 签名函数扫描的漏网点断言（通用 HMAC
工具、header token 比对、存量哈希比对、MFA/API-key 校验）。
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import time

import pytest

BODY = '{"x":1}'
SECRET = "shh"


def _cfg():
    from src.integrations.base_adapter import AuthType, IntegrationConfig

    return IntegrationConfig(
        name="probe",
        base_url="https://example.invalid",
        auth_type=AuthType.BEARER_TOKEN,
        api_key=SECRET,
        client_secret=SECRET,
        webhook_secret=SECRET,
        password=SECRET,
    )


def _figma_cfg():
    cfg = _cfg()
    cfg.base_url = "https://api.figma.com/v1"
    return cfg


def _dropbox_cfg():
    cfg = _cfg()
    cfg.base_url = "https://api.dropboxapi.com"
    return cfg


def _trello_cfg():
    # Trello pins its vendor host (key+token query params
    # never go to an arbitrary host, adapter-check-c).
    cfg = _cfg()
    cfg.base_url = "https://api.trello.com"
    return cfg


def _pagerduty_cfg():
    # PagerDuty pins its vendor host (Authorization token
    # never goes to an arbitrary host, pagerduty-check).
    cfg = _cfg()
    cfg.base_url = "https://api.pagerduty.com"
    return cfg


def _hex(message: bytes) -> str:
    return hmac.new(SECRET.encode(), message, hashlib.sha256).hexdigest()


def _cases():
    """(name, verify(sig)->bool, good_sig) for the 11 unmounted adapters."""
    ts = str(int(time.time()))
    plain = _hex(BODY.encode())
    from src.integrations.airtable_adapter import AirtableAdapter
    from src.integrations.asana_adapter import AsanaAdapter
    from src.integrations.brevo_adapter import BrevoAdapter
    from src.integrations.dropbox_adapter import DropboxAdapter
    from src.integrations.figma_adapter import FigmaAdapter
    from src.integrations.hubspot_adapter import HubSpotAdapter
    from src.integrations.linear_adapter import LinearAdapter
    from src.integrations.pagerduty_adapter import PagerDutyAdapter
    from src.integrations.shopify_adapter import ShopifyAdapter
    from src.integrations.stripe_adapter import StripeAdapter
    from src.integrations.trello_adapter import TrelloAdapter

    return [
        ("airtable", lambda s: AirtableAdapter(_cfg()).verify_webhook(BODY, s, SECRET), plain),
        ("asana", lambda s: AsanaAdapter(_cfg()).verify_webhook(BODY, s, SECRET), plain),
        ("brevo", lambda s: BrevoAdapter(_cfg()).verify_webhook(BODY, s, SECRET), plain),
        ("dropbox", lambda s: DropboxAdapter(_dropbox_cfg()).verify_webhook(BODY, s, SECRET), plain),
        ("figma", lambda s: FigmaAdapter(_figma_cfg()).verify_webhook(BODY, ts, s, SECRET),
         _hex(f"{ts}\n{BODY}".encode())),
        ("hubspot", lambda s: HubSpotAdapter(_cfg()).verify_webhook_signature(BODY, s, ts),
         _hex(f"{ts}{BODY}".encode())),
        ("linear", lambda s: LinearAdapter(_cfg()).verify_webhook(BODY, s, SECRET), plain),
        ("pagerduty", lambda s: PagerDutyAdapter(_pagerduty_cfg()).verify_webhook(BODY, s, SECRET),
         f"v1={plain}"),
        ("shopify", lambda s: ShopifyAdapter(_cfg()).verify_webhook(BODY.encode(), s),
         base64.b64encode(
             hmac.new(SECRET.encode(), BODY.encode(), hashlib.sha256).digest()
         ).decode()),
        ("stripe", lambda s: StripeAdapter(_cfg()).verify_webhook(BODY, s, SECRET),
         f"t={ts},v1={_hex(f'{ts}.{BODY}'.encode())}"),
        ("trello", lambda s: TrelloAdapter(_trello_cfg()).verify_webhook_signature(
            BODY, s, "https://cb.example.com/hook"),
         base64.b64encode(
             hmac.new(SECRET.encode(),
                      (BODY + "https://cb.example.com/hook").encode(),
                      hashlib.sha1).digest()
         ).decode()),
    ]


# 时间戳必须在用例执行时现取：收集期生成的 ts 在慢 shard 上会超出
# stripe/hubspot 的重放容忍窗，正确签名也被判过期（本地整批实测）。
IDS = [name for name, _, _ in _cases()]


@pytest.mark.parametrize("idx", range(len(IDS)), ids=IDS)
def test_unmounted_adapter_webhook_good_and_wrong_signature(idx):
    name, verify, good = _cases()[idx]
    assert verify(good) is True, name
    assert verify("deadbeef") is False, name


@pytest.mark.parametrize("idx", range(len(IDS)), ids=IDS)
def test_unmounted_adapter_webhook_malformed_signature_rejected_not_raised(idx):
    name, verify, good = _cases()[idx]
    assert verify(None) is False, name
    assert verify(good.encode()) is False, name
    assert verify("sïg") is False, name
    assert verify("") is False, name


# ---------------------------------------------------------------------------
# 全仓同类 verify 签名函数扫描：漏网点硬化断言
# ---------------------------------------------------------------------------

def test_hmac_utils_malformed_expected_rejected_not_raised():
    from src.security.encryption import HmacUtils, SecureRandom

    mac = HmacUtils.sha256(b"k", b"m")
    assert HmacUtils.verify_sha256(b"k", b"m", mac) is True
    assert HmacUtils.verify_sha256(b"k", b"m", "deadbeef") is False
    for bad in (None, "", "sïg", 123):
        assert HmacUtils.verify_sha256(b"k", b"m", bad) is False
        assert HmacUtils.verify_sha512(b"k", b"m", bad) is False
    assert HmacUtils.verify_sha256(None, b"m", mac) is False
    assert HmacUtils.verify_sha256(b"k", None, mac) is False
    # bytes 期望值仍按 bytes 摘要比对（既有语义不变）
    raw = HmacUtils.sha256(b"k", b"m", hex_digest=False)
    assert HmacUtils.verify_sha256(b"k", b"m", raw) is True
    assert SecureRandom.compare_digest("abc", "abc") is True
    assert SecureRandom.compare_digest("sïg", "sïg") is True
    assert SecureRandom.compare_digest("abc", b"abc") is False
    assert SecureRandom.compare_digest(None, "abc") is False
    assert SecureRandom.compare_digest("", "") is True


def test_encryption_manager_hmac_verify_malformed_signature():
    from src.security.encryption import EncryptionManager

    mgr = object.__new__(EncryptionManager)
    mgr._master_key = b"0" * 32
    sig = mgr.hmac_sign("data")
    assert mgr.hmac_verify("data", sig) is True
    for bad in (None, "", "sïg", sig.encode()):
        assert mgr.hmac_verify("data", bad) is False
    assert mgr.hmac_verify(None, sig) is False


def test_vault_verify_api_key_hash_malformed():
    from src.security.vault_crypto import VaultTransitCrypto

    crypto = object.__new__(VaultTransitCrypto)
    crypto.hash_api_key = lambda raw, key_name="x": "ab" * 32
    assert crypto.verify_api_key_hash("raw", "ab" * 32) is True
    for raw, stored in ((None, "ab" * 32), ("", "ab" * 32),
                        ("raw", None), ("raw", ""), ("raw", "sïg"),
                        ("raw", b"ab" * 32)):
        assert crypto.verify_api_key_hash(raw, stored) is False


def test_identity_code_and_tag_matches_malformed():
    from src.kernels.identity._accounts import code_matches, hash_code
    from src.kernels.identity._persistence import (
        account_tag_matches, compute_row_tag, tag_matches,
    )

    stored = hash_code("ABC123")
    assert code_matches("ABC123", stored) is True
    for code, s in ((None, stored), ("", stored), (b"ABC123", stored),
                    ("ABC123", None), ("ABC123", "sïg")):
        assert code_matches(code, s) is False
    entry = {"id": "x"}
    tag = compute_row_tag(entry, "9f2c7a41b8e05d63c1f4a9276b3e58d0")
    assert tag_matches(entry, "9f2c7a41b8e05d63c1f4a9276b3e58d0", tag) is True
    for bad_tag in (None, "", b"tag", "sïg:abc", tag + "ï"):
        assert tag_matches(entry, "9f2c7a41b8e05d63c1f4a9276b3e58d0", bad_tag) is False
        assert account_tag_matches(entry, "9f2c7a41b8e05d63c1f4a9276b3e58d0", bad_tag) is False
    assert tag_matches(entry, None, tag) is False


def test_backup_code_index_non_ascii_stored():
    from src.gateway.totp import _backup_code_index, _hash_backup_code

    hashes = ["sïg", _hash_backup_code("ABCD-EFGH-IJKL-MNOP")]
    assert _backup_code_index(hashes, "ABCD-EFGH-IJKL-MNOP") == 1
    assert _backup_code_index(hashes, "ZZZZ-ZZZZ-ZZZZ-ZZZZ") is None
    assert _backup_code_index(hashes, None) is None


def test_authentication_malformed_code_and_key():
    from src.security.authentication import (
        MfaManager, TotpMfaProvider,
    )

    provider = TotpMfaProvider()
    for secret, code in ((None, "123456"), ("", "123456"),
                         ("JBSWY3DPEHPK3PXP", None),
                         ("JBSWY3DPEHPK3PXP", "sïg"),
                         ("JBSWY3DPEHPK3PXP", b"123456")):
        assert provider.verify_code(secret, code) is False
        assert not hasattr(provider, "_verify_manual")  # pyotp 单权威，无手写回落
    mgr = MfaManager()
    for bad in (None, "", b"123456", "sïg"):
        assert mgr.verify("nobody", bad) is False
    from src.security.api_keys import APIKeyManager

    keys = APIKeyManager()
    for bad in (None, "", b"key", 123):
        assert keys.validate_key(bad) is None


def test_header_token_compares_non_ascii_not_raised(monkeypatch):
    from types import SimpleNamespace

    from fastapi import HTTPException

    from src.gateway import device_sessions, observability

    monkeypatch.setattr(device_sessions, "load_relay_secret", lambda: "s3cret")
    req = SimpleNamespace(
        client=SimpleNamespace(host="127.0.0.1"),
        headers={device_sessions.RELAY_HEADER: "sïg"},
    )
    assert device_sessions.relay_authorized(req) is False
    req.headers[device_sessions.RELAY_HEADER] = "s3cret"
    assert device_sessions.relay_authorized(req) is True

    monkeypatch.setattr(observability, "_metrics_token", lambda: "tok")
    req2 = SimpleNamespace(headers={"authorization": "Bearer sïg"})
    with pytest.raises(HTTPException) as exc:
        observability._authorize_metrics(req2)
    assert exc.value.status_code == 403
    req2.headers["authorization"] = "Bearer tok"
    observability._authorize_metrics(req2)  # 不抛即通过


def test_ops_console_verify_password_malformed():
    from src.ai.ops_console import OpsStateStore

    store = object.__new__(OpsStateStore)
    store._load = lambda: {"lock": {"hash": "sïg", "salt": "zz"}}
    for bad in (None, "", b"pw", "pw"):
        assert store.verify_password(bad) is False


def test_selfmod_consume_token_malformed():
    from src.selfmod.service import ConfirmationRequired, SelfModService

    svc = object.__new__(SelfModService)
    svc.get = lambda pid: {"token_hash": "sïg", "token_stage": "test"}
    for bad in (None, "", b"tok", "tok"):
        with pytest.raises(ConfirmationRequired):
            svc._consume_token("p1", bad, "test")
