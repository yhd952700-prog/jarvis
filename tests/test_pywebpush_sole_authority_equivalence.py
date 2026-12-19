"""Global expansion batch 11 shard A: pywebpush sole-authority equivalence.

The hand-written RFC 8291 aes128gcm encrypt/decrypt pair and RFC 8292
VAPID JWT in ``src/tasks/webpush.py`` were kept for one release as a
``legacy`` fallback plus shadow cross-check after the 2026-12-17
replacement audit made pywebpush/py-vapid the default.  pywebpush is a
declared runtime dependency (lock: pywebpush 2.5.0 / py-vapid 1.9.6 /
http-ece 1.2.3) and the shadow tests already proved both directions
cross-decrypt, so the hand-written second implementation is deleted:
pywebpush (encode) + py-vapid (VAPID) + http-ece (drill decrypt) are
the sole protocol authority.  Setting the old backend env to ``legacy``
must not resurrect a hand-written path, and a missing pywebpush must
fail closed instead of silently falling back.
"""

from __future__ import annotations

import base64
import json
import os
import struct
import sys
from pathlib import Path

import pytest
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives.asymmetric.utils import encode_dss_signature

from src.tasks import webpush


@pytest.fixture(autouse=True)
def _data_dir(tmp_path, monkeypatch):
    monkeypatch.setenv("JARVIS_DATA_DIR", str(tmp_path))
    monkeypatch.setattr(webpush, "_resolve_host_ips", lambda host: ["8.8.8.8"])
    return tmp_path


def _ua_subscription(endpoint="https://fcm.googleapis.com/fcm/send/abc"):
    key = ec.generate_private_key(ec.SECP256R1())
    numbers = key.public_key().public_numbers()
    raw = b"\x04" + numbers.x.to_bytes(32, "big") + numbers.y.to_bytes(32, "big")
    b64 = lambda b: base64.urlsafe_b64encode(b).rstrip(b"=").decode()  # noqa: E731
    return key, {
        "endpoint": endpoint,
        "keys": {"p256dh": b64(raw), "auth": b64(os.urandom(16))},
    }


def _b64url_decode(text: str) -> bytes:
    return base64.urlsafe_b64decode(text + "=" * (-len(text) % 4))


# --- sole authority: the hand-written second implementation is gone --------


def test_no_legacy_handwritten_symbols():
    for name in (
        "BACKEND_LEGACY",
        "_vapid_jwt_legacy",
        "_vapid_jwt",
        "_encrypt_payload_legacy",
        "_decrypt_payload_legacy",
    ):
        assert not hasattr(webpush, name), name


def test_source_has_no_handwritten_push_crypto():
    source = Path(webpush.__file__).read_text(encoding="utf-8")
    for marker in ("HKDF", "AESGCM", "WebPush: info", "Content-Encoding: aes128gcm\\x00"):
        assert marker not in source, marker


def test_backend_is_always_pywebpush(monkeypatch):
    monkeypatch.delenv(webpush.BACKEND_ENV, raising=False)
    assert webpush.push_backend() == "pywebpush"
    assert webpush.push_status("owner1")["backend"] == "pywebpush"


@pytest.mark.parametrize("value", ["legacy", "handwritten", "old", "bogus"])
def test_legacy_env_value_does_not_resurrect_handwritten(monkeypatch, value):
    monkeypatch.setenv(webpush.BACKEND_ENV, value)
    assert webpush.push_backend() == "pywebpush"


def test_missing_pywebpush_fails_closed(monkeypatch):
    _ua_key, sub = _ua_subscription()
    monkeypatch.setitem(sys.modules, "pywebpush", None)
    with pytest.raises(ImportError):
        webpush.encrypt_payload(b"{}", sub["keys"]["p256dh"], sub["keys"]["auth"])


# --- equivalence: wire contract unchanged -----------------------------------


@pytest.mark.parametrize(
    "payload",
    [
        b"{}",
        json.dumps(webpush.REMINDER_PUSH, ensure_ascii=False).encode(),
        "贾维斯提醒".encode() * 40,
        b"x" * 5000,  # multi-record: hand-written single-record path capped here
    ],
)
def test_encrypt_decrypt_roundtrip(payload):
    ua_key, sub = _ua_subscription()
    body = webpush.encrypt_payload(payload, sub["keys"]["p256dh"], sub["keys"]["auth"])
    assert payload[:32] not in body or len(payload) < 32
    # aes128gcm header shape: salt 16B + record size + idlen 65 (uncompressed point)
    assert struct.unpack(">I", body[16:20])[0] == 4096
    assert body[20] == 65
    assert webpush.decrypt_payload(body, ua_key, sub["keys"]["auth"]) == payload


def test_tampered_ciphertext_rejected():
    ua_key, sub = _ua_subscription()
    body = bytearray(
        webpush.encrypt_payload(b"hello", sub["keys"]["p256dh"], sub["keys"]["auth"])
    )
    body[-1] ^= 0x01
    with pytest.raises(Exception):
        webpush.decrypt_payload(bytes(body), ua_key, sub["keys"]["auth"])


def test_wrong_auth_secret_rejected():
    ua_key, sub = _ua_subscription()
    body = webpush.encrypt_payload(b"hello", sub["keys"]["p256dh"], sub["keys"]["auth"])
    wrong_auth = base64.urlsafe_b64encode(os.urandom(16)).rstrip(b"=").decode()
    with pytest.raises(Exception):
        webpush.decrypt_payload(body, ua_key, wrong_auth)


def test_vapid_authorization_same_key_and_claims(monkeypatch):
    monkeypatch.setenv(webpush.VAPID_SUBJECT_ENV, "ops@example.org")
    header = webpush._vapid_authorization("https://push.example.com")
    assert header.startswith("vapid t=")
    token, _, k = header[len("vapid t="):].partition(",")
    assert k.strip().removeprefix("k=") == webpush.vapid_public_key()
    head_b64, claims_b64, sig_b64 = token.split(".")
    claims = json.loads(_b64url_decode(claims_b64))
    assert claims["aud"] == "https://push.example.com"
    assert claims["sub"] == "mailto:ops@example.org"
    raw_sig = _b64url_decode(sig_b64)
    r, s = int.from_bytes(raw_sig[:32], "big"), int.from_bytes(raw_sig[32:], "big")
    public = serialization.load_pem_private_key(
        webpush._key_path().read_bytes(), password=None
    ).public_key()
    public.verify(
        encode_dss_signature(r, s),
        f"{head_b64}.{claims_b64}".encode(),
        ec.ECDSA(hashes.SHA256()),
    )


def test_send_flow_under_legacy_env_still_pywebpush(monkeypatch):
    monkeypatch.setenv(webpush.BACKEND_ENV, "legacy")
    webpush.set_push_enabled(True)
    assert webpush.push_status("owner1")["backend"] == "pywebpush"
    ua_key, sub = _ua_subscription()
    webpush.add_subscription("owner1", sub)
    seen = {}

    def poster(url, body, headers):
        seen.update(url=url, body=body, headers=headers)
        return 201

    result = webpush.send_push(webpush.REMINDER_PUSH, account="owner1", poster=poster)
    assert result["sent"] == 1
    assert seen["headers"]["Authorization"].startswith("vapid t=")
    assert ",k=" in seen["headers"]["Authorization"]
    plain = webpush.decrypt_payload(seen["body"], ua_key, sub["keys"]["auth"])
    assert json.loads(plain.decode()) == webpush.REMINDER_PUSH
