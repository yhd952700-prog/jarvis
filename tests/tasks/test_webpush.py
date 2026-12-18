"""V2(c)：Web Push——加密往返、开关口径、订阅门禁、失效清理、JWT 验签。

2026-12-17 替换审计 16 类：默认后端 pywebpush，legacy 手写实现保留
一版回退；本文件含新旧影子对拍（双向交叉解密 + VAPID 头一致性）。
"""

from __future__ import annotations

import base64
import json
import os
import stat

import pytest
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives.asymmetric.utils import encode_dss_signature

from src.tasks import webpush


@pytest.fixture(autouse=True)
def _data_dir(tmp_path, monkeypatch):
    monkeypatch.setenv("JARVIS_DATA_DIR", str(tmp_path))
    # P1 N2：endpoint 校验含 DNS 解析——测试打桩为公网 IP，不走真实 DNS。
    monkeypatch.setattr(webpush, "_resolve_host_ips", lambda host: ["8.8.8.8"])
    return tmp_path


def _ua_subscription():
    """造一对浏览器侧密钥（模拟 PushManager.subscribe 的产物）。"""
    key = ec.generate_private_key(ec.SECP256R1())
    numbers = key.public_key().public_numbers()
    raw = b"\x04" + numbers.x.to_bytes(32, "big") + numbers.y.to_bytes(32, "big")
    b64 = lambda b: base64.urlsafe_b64encode(b).rstrip(b"=").decode()
    return key, {
        "endpoint": "https://fcm.googleapis.com/fcm/send/abc",
        "keys": {"p256dh": b64(raw), "auth": b64(os.urandom(16))},
    }


def test_encrypt_decrypt_roundtrip():
    ua_key, sub = _ua_subscription()
    payload = json.dumps(webpush.REMINDER_PUSH, ensure_ascii=False).encode()
    body = webpush.encrypt_payload(payload, sub["keys"]["p256dh"], sub["keys"]["auth"])
    assert webpush.REMINDER_PUSH["body"].encode() not in body  # 密文里没有明文
    plain = webpush.decrypt_payload(body, ua_key, sub["keys"]["auth"])
    assert json.loads(plain.decode())["title"] == "贾维斯提醒"


def test_vapid_jwt_verifies_with_public_key():
    token = webpush._vapid_jwt("https://push.example.com")
    head_b64, claims_b64, sig_b64 = token.split(".")
    decode = lambda s: base64.urlsafe_b64decode(s + "=" * (-len(s) % 4))
    claims = json.loads(decode(claims_b64))
    assert claims["aud"] == "https://push.example.com"
    assert claims["sub"].startswith("mailto:")
    raw_sig = decode(sig_b64)
    r, s = int.from_bytes(raw_sig[:32], "big"), int.from_bytes(raw_sig[32:], "big")
    public = serialization.load_pem_private_key(
        webpush._key_path().read_bytes(), password=None
    ).public_key()
    public.verify(
        encode_dss_signature(r, s),
        f"{head_b64}.{claims_b64}".encode(),
        ec.ECDSA(hashes.SHA256()),
    )


def test_private_key_file_is_0600(_data_dir):
    webpush.vapid_public_key()
    mode = stat.S_IMODE(os.stat(webpush._key_path()).st_mode)
    assert mode == 0o600


def test_disabled_by_default_and_subscribe_rejected():
    assert webpush.push_enabled() is False
    _ua_key, sub = _ua_subscription()
    with pytest.raises(ValueError, match="总开关"):
        webpush.add_subscription("owner1", sub)
    result = webpush.send_push(webpush.TEST_PUSH, account="owner1")
    assert result == {"sent": 0, "failed": 0, "reason": "disabled"}


def test_send_flow_and_expired_cleanup():
    webpush.set_push_enabled(True)
    ua_key, sub = _ua_subscription()
    webpush.add_subscription("owner1", sub)
    assert webpush.push_status("owner1")["subscriptions_here"] == 1

    seen = {}

    def poster(url, body, headers):
        seen["url"] = url
        seen["body"] = body
        seen["headers"] = headers
        return 201

    result = webpush.send_push(webpush.REMINDER_PUSH, account="owner1", poster=poster)
    assert result["sent"] == 1
    assert seen["headers"]["Authorization"].startswith("vapid t=")
    assert seen["headers"]["Content-Encoding"] == "aes128gcm"
    plain = webpush.decrypt_payload(seen["body"], ua_key, sub["keys"]["auth"])
    assert json.loads(plain.decode()) == webpush.REMINDER_PUSH

    # 端点失效（410）→ 订阅被清，不再反复打
    result = webpush.send_push(
        webpush.REMINDER_PUSH, account="owner1", poster=lambda u, b, h: 410
    )
    assert result["expired_removed"] == 1
    assert webpush.list_subscriptions("owner1") == []


def test_account_isolation():
    webpush.set_push_enabled(True)
    _k1, sub1 = _ua_subscription()
    _k2, sub2 = _ua_subscription()
    sub2 = {**sub2, "endpoint": "https://fcm.googleapis.com/fcm/send/xyz"}
    webpush.add_subscription("owner1", sub1)
    webpush.add_subscription("owner2", sub2)
    hits = []
    webpush.send_push(
        webpush.TEST_PUSH,
        account="owner1",
        poster=lambda u, b, h: hits.append(u) or 200,
    )
    assert hits == ["https://fcm.googleapis.com/fcm/send/abc"]


# ── 替换审计 16 类：pywebpush 默认后端 + legacy 回退 + 影子对拍 ──────────


def test_default_backend_is_pywebpush(monkeypatch):
    monkeypatch.delenv(webpush.BACKEND_ENV, raising=False)
    assert webpush.push_backend() == webpush.BACKEND_PYWEBPUSH
    assert webpush.push_status("owner1")["backend"] == "pywebpush"


def test_shadow_cross_decrypt_new_and_legacy():
    """影子对拍：新加密→旧解密、旧加密→新解密，双向都须还原明文。"""
    ua_key, sub = _ua_subscription()
    payload = json.dumps(webpush.REMINDER_PUSH, ensure_ascii=False).encode()
    p256dh, auth = sub["keys"]["p256dh"], sub["keys"]["auth"]

    new_body = webpush._encrypt_payload_pywebpush(
        payload, sub["endpoint"], p256dh, auth
    )
    assert webpush.REMINDER_PUSH["body"].encode() not in new_body
    assert webpush._decrypt_payload_legacy(new_body, ua_key, auth) == payload
    assert webpush.decrypt_payload(new_body, ua_key, auth) == payload

    old_body = webpush._encrypt_payload_legacy(payload, p256dh, auth)
    assert webpush.decrypt_payload(old_body, ua_key, auth) == payload
    assert webpush._decrypt_payload_legacy(old_body, ua_key, auth) == payload

    # aes128gcm 头同构：salt 16B + rs=4096 + idlen=65（未压缩点）
    import struct

    for body in (new_body, old_body):
        assert struct.unpack(">I", body[16:20])[0] == 4096
        assert body[20] == 65
        assert len(body) == len(new_body)


def test_vapid_authorization_both_backends_same_key():
    """两路 Authorization 的 k 都是存量 VAPID 公钥，JWT 都能验签。"""

    def decode(s):
        return base64.urlsafe_b64decode(s + "=" * (-len(s) % 4))
    public = serialization.load_pem_private_key(
        webpush._key_path().read_bytes()
        if webpush._key_path().is_file()
        else _seed_vapid_key(),
        password=None,
    ).public_key()
    for backend in (webpush.BACKEND_PYWEBPUSH, webpush.BACKEND_LEGACY):
        header = webpush._vapid_authorization("https://push.example.com", backend)
        assert header.startswith("vapid t=")
        token, _, k = header[len("vapid t="):].partition(",")
        k = k.strip().removeprefix("k=")
        assert k == webpush.vapid_public_key()  # 存量订阅无需重订
        head_b64, claims_b64, sig_b64 = token.split(".")
        claims = json.loads(decode(claims_b64))
        assert claims["aud"] == "https://push.example.com"
        assert claims["sub"] == webpush.vapid_subject()
        raw_sig = decode(sig_b64)
        r, s = int.from_bytes(raw_sig[:32], "big"), int.from_bytes(raw_sig[32:], "big")
        public.verify(
            encode_dss_signature(r, s),
            f"{head_b64}.{claims_b64}".encode(),
            ec.ECDSA(hashes.SHA256()),
        )


def _seed_vapid_key() -> bytes:
    webpush.vapid_public_key()
    return webpush._key_path().read_bytes()


def test_legacy_backend_flag_send_flow(monkeypatch):
    """flag 回退：legacy 路径发送全流程与旧口径一致（含 ", k=" 格式）。"""
    monkeypatch.setenv(webpush.BACKEND_ENV, "legacy")
    assert webpush.push_backend() == webpush.BACKEND_LEGACY
    webpush.set_push_enabled(True)
    assert webpush.push_status("owner1")["backend"] == "legacy"
    ua_key, sub = _ua_subscription()
    webpush.add_subscription("owner1", sub)
    seen = {}

    def poster(url, body, headers):
        seen.update(url=url, body=body, headers=headers)
        return 201

    result = webpush.send_push(webpush.REMINDER_PUSH, account="owner1", poster=poster)
    assert result["sent"] == 1
    assert ", k=" in seen["headers"]["Authorization"]
    plain = webpush._decrypt_payload_legacy(seen["body"], ua_key, sub["keys"]["auth"])
    assert json.loads(plain.decode()) == webpush.REMINDER_PUSH


def test_unknown_backend_value_falls_back_to_default(monkeypatch):
    monkeypatch.setenv(webpush.BACKEND_ENV, "bogus-backend")
    assert webpush.push_backend() == webpush.BACKEND_PYWEBPUSH


def test_vapid_subject_default_is_generic_placeholder(monkeypatch):
    """未设 env：sub 是通用占位，仓库不带真实联系邮箱。"""
    monkeypatch.delenv(webpush.VAPID_SUBJECT_ENV, raising=False)
    assert webpush.vapid_subject() == webpush.DEFAULT_VAPID_SUBJECT
    assert webpush.DEFAULT_VAPID_SUBJECT == "mailto:jarvis@example.com"


def test_vapid_subject_env_injection(monkeypatch):
    """env 注入：裸邮箱补 mailto:，完整 URI 原样，不合法回占位。"""
    monkeypatch.setenv(webpush.VAPID_SUBJECT_ENV, "ops@example.org")
    assert webpush.vapid_subject() == "mailto:ops@example.org"
    monkeypatch.setenv(webpush.VAPID_SUBJECT_ENV, "mailto:ops@example.org")
    assert webpush.vapid_subject() == "mailto:ops@example.org"
    monkeypatch.setenv(webpush.VAPID_SUBJECT_ENV, "https://example.org/contact")
    assert webpush.vapid_subject() == "https://example.org/contact"
    monkeypatch.setenv(webpush.VAPID_SUBJECT_ENV, "not a uri")
    assert webpush.vapid_subject() == webpush.DEFAULT_VAPID_SUBJECT


def test_vapid_jwt_carries_env_subject(monkeypatch):
    """env 设的联系方式真的进 JWT sub（legacy 路径可解码核对）。"""
    monkeypatch.setenv(webpush.VAPID_SUBJECT_ENV, "ops@example.org")
    token = webpush._vapid_jwt_legacy("https://push.example.com")
    claims_b64 = token.split(".")[1]
    claims = json.loads(
        base64.urlsafe_b64decode(claims_b64 + "=" * (-len(claims_b64) % 4))
    )
    assert claims["sub"] == "mailto:ops@example.org"
