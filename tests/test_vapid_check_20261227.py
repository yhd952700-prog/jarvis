"""Vapid check 20261227: docs/VAPID-CHECK-20261227.md."""
from __future__ import annotations

import base64
import os

import pytest

SECRET = "sk-probeSECRET0123456789abcdef"


@pytest.fixture()
def push(tmp_path, monkeypatch):
    from src.tasks import webpush

    monkeypatch.setattr(webpush, "push_dir", lambda: tmp_path / "push")
    monkeypatch.setattr(webpush, "_resolve_host_ips", lambda h: ["8.8.8.8"])
    return webpush


def _b64(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode()


def _ua_keys():
    from cryptography.hazmat.primitives.asymmetric import ec

    ua = ec.generate_private_key(ec.SECP256R1())
    nums = ua.public_key().public_numbers()
    pub = _b64(b"\x04" + nums.x.to_bytes(32, "big")
               + nums.y.to_bytes(32, "big"))
    return ua, pub, _b64(os.urandom(16))


class EvilStr(str):
    def strip(self, *a):
        return SECRET

    def endswith(self, *a):
        return True


class EvilBytes(bytes):
    def __len__(self):
        return 1


def test_audience_judged_origin_only(push):
    header = push._vapid_authorization("https://push.example.com")
    assert header.startswith("vapid t=")
    for bad in (SECRET, "http://push.example.com", "https://127.0.0.1",
                "https://push.example.com:99999",
                "https://push.example.com#" + SECRET,
                "https://push.example.com/path",
                "https://user:pass@push.example.com",
                "https://push.example.com\n", "", None, 123, ["x"],
                EvilStr("https://push.example.com")):
        with pytest.raises(ValueError):
            push._vapid_authorization(bad)


def test_encrypt_decrypt_shapes_bounded(push):
    ua, pub, auth = _ua_keys()
    body = push.encrypt_payload(b"hello", pub, auth)
    assert push.decrypt_payload(body, ua, auth) == b"hello"
    for args in (("hello", pub, auth), (None, pub, auth),
                 (b"x" * 200000, pub, auth),
                 (EvilBytes(b"x" * 5000), pub, auth),
                 (b"hi", EvilStr(pub), auth), (b"hi", SECRET, auth),
                 (b"hi", pub, _b64(b"1234"))):
        with pytest.raises(ValueError):
            push.encrypt_payload(*args)
    with pytest.raises(ValueError):
        push.encrypt_payload(b"hi", pub, auth, endpoint=SECRET)
    for args in ((EvilBytes(body), ua, auth), (b"x" * 500000, ua, auth),
                 (body, ua, EvilStr(auth)), (body, SECRET, auth),
                 (body, None, auth)):
        with pytest.raises(ValueError):
            push.decrypt_payload(*args)


def test_host_and_b64_exact(push):
    assert push._host_allowed(EvilStr("evil.example")) is False
    assert push._host_allowed("fcm.googleapis.com") is True
    assert push._ip_is_public(EvilStr("8.8.8.8")) is False
    assert push._ip_is_public("8.8.8.8") is True
    with pytest.raises(ValueError):
        push._b64url_decode(EvilStr("AAAA"))
    with pytest.raises(ValueError):
        push._b64url_decode("A" * 2000000)


def test_push_dir_symlink_refused(push, tmp_path, monkeypatch):
    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()
    link = tmp_path / "linkpush"
    link.symlink_to(elsewhere, target_is_directory=True)
    monkeypatch.setattr(push, "push_dir", lambda: link)
    with pytest.raises(ValueError):
        push.vapid_public_key()
    assert list(elsewhere.iterdir()) == []


def test_default_poster_judged(push, monkeypatch):
    import src.common.http_client as hc

    seen = {}

    class Resp:
        status_code = 201

    monkeypatch.setattr(
        hc, "http_request",
        lambda *a, **k: seen.update(a=a, k=k) or Resp())
    # vapid-check b: the poster only forwards a VAPID token
    # judged for this endpoint's audience; the old garbage
    # t=x/k=y fixture is exactly what now refuses.
    assert push._default_poster(
        "https://fcm.googleapis.com/x", b"body",
        {"Authorization": push._vapid_authorization(
            "https://fcm.googleapis.com")}) == 201
    for url, body, headers in (
            (SECRET, b"body", {}),
            ("http://fcm.googleapis.com/x", b"body", {}),
            ("https://fcm.googleapis.com/x", b"x" * 1000000, {}),
            ("https://fcm.googleapis.com/x", b"body",
             {"Authorization": "vapid t=x\r\nInjected: y"}),
            ("https://fcm.googleapis.com/x", b"body", {"Bad Key": "v"})):
        with pytest.raises(ValueError):
            push._default_poster(url, body, headers)
