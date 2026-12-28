"""Vapid check b 20261228: docs/VAPID-CHECK-B-20261228.md."""
from __future__ import annotations

import base64
import json
import time

import pytest

SECRET = "sk-live-1234567890abcdef"


@pytest.fixture()
def push(tmp_path, monkeypatch):
    from src.tasks import webpush

    monkeypatch.setattr(webpush, "push_dir", lambda: tmp_path / "push")
    monkeypatch.setattr(webpush, "_resolve_host_ips", lambda h: ["8.8.8.8"])
    return webpush


def _b64(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode()


def _jwt(aud="https://fcm.googleapis.com", exp=None, sub="mailto:a@example.com",
         header=None, claims_extra=None, sig=b"x" * 64):
    head = {"typ": "JWT", "alg": "ES256"}
    if header is not None:
        head = header
    claims = {"aud": aud, "exp": exp or int(time.time()) + 3600, "sub": sub}
    if claims_extra:
        claims.update(claims_extra)
    return ".".join((_b64(json.dumps(head).encode()),
                     _b64(json.dumps(claims).encode()), _b64(sig)))


def _auth(push, **kw):
    return f"vapid t={_jwt(**kw)}, k={push.vapid_public_key()}"


def _poster(push, monkeypatch):
    import src.common.http_client as hc

    calls = []

    class Resp:
        status_code = 201

    monkeypatch.setattr(
        hc, "http_request",
        lambda *a, **k: calls.append((a, k)) or Resp())
    return calls


def test_poster_authorization_judged_for_audience(push, monkeypatch):
    calls = _poster(push, monkeypatch)
    good = _auth(push)
    assert push._default_poster(
        "https://fcm.googleapis.com/fcm/send/abc", b"cipher",
        {"Authorization": good, "Content-Encoding": "aes128gcm",
         "TTL": "86400"}) == 201
    assert len(calls) == 1
    for url, auth in (
            # A JWT signed for FCM replayed to Mozilla, garbage and
            # bearer secrets all rode to the wire (vapid-check b).
            ("https://updates.push.services.mozilla.com/wpush/v2/abc", good),
            ("https://fcm.googleapis.com/fcm/send/abc",
             "vapid t=garbage, k=garbage"),
            ("https://fcm.googleapis.com/fcm/send/abc",
             f"Bearer {SECRET}"),
            ("https://fcm.googleapis.com/fcm/send/abc",
             _auth(push, exp=int(time.time()) - 10)),
            ("https://fcm.googleapis.com/fcm/send/abc",
             _auth(push, exp=int(time.time()) + 48 * 3600)),
            ("https://fcm.googleapis.com/fcm/send/abc",
             _auth(push, sub=f"mailto:{SECRET}@example.com")),
            ("https://fcm.googleapis.com/fcm/send/abc",
             _auth(push, header={"typ": "JWT", "alg": "none"})),
            ("https://fcm.googleapis.com/fcm/send/abc",
             f"vapid t={_jwt()}, k={'A' * 87}"),
            ("https://fcm.googleapis.com/fcm/send/abc", None),
    ):
        headers = {} if auth is None else {"Authorization": auth}
        with pytest.raises(ValueError):
            push._default_poster(url, b"cipher", headers)
    assert len(calls) == 1


def test_poster_headers_semantics_judged(push, monkeypatch):
    calls = _poster(push, monkeypatch)
    base = {"Authorization": _auth(push),
            "Content-Encoding": "aes128gcm",
            "Content-Type": "application/octet-stream", "TTL": "86400"}
    assert push._default_poster(
        "https://fcm.googleapis.com/x", b"cipher", dict(base)) == 201
    for extra in ({"X-Api-Key": SECRET}, {"TTL": "-1"},
                  {"TTL": "999999999999"}, {"TTL": "forever"},
                  {"TTL": "086400"}, {"Content-Encoding": "identity"},
                  {"Content-Type": "text/plain"},
                  {"Topic": SECRET}, {"Topic": "x" * 33},
                  {"Urgency": "critical-now-please"}):
        headers = dict(base)
        headers.update(extra)
        with pytest.raises(ValueError):
            push._default_poster(
                "https://fcm.googleapis.com/x", b"cipher", headers)
    assert len(calls) == 1
    ok = dict(base, Urgency="high", Topic="reminder-1")
    assert push._default_poster(
        "https://fcm.googleapis.com/x", b"cipher", ok) == 201


def test_subject_canonical_judged(push):
    from src.common.notify_value import vapid_subject_or_none as sub

    assert sub("ops@example.com") == "mailto:ops@example.com"
    assert sub("MAILTO:Ops@EXAMPLE.COM") == "mailto:Ops@example.com"
    assert sub("https://EXAMPLE.com./contact") == \
        "https://example.com/contact"
    assert sub("https://example.com/contact") == \
        "https://example.com/contact"
    for bad in ("mailto:a@b.com?subject=hi", "mailto:a@[127.0.0.1]",
                "mailto:a@-b.com", "mailto:a@b-.com", "mailto:a..b@c.com",
                "mailto:.a@b.com", "mailto:a.@b.com", "mailto:a@b..com",
                "https://localhost./x", "https://[::1]/contact",
                "https://foo_bar.example.com/contact",
                "https://example/contact"):
        assert sub(bad) is None, bad


def test_push_dir_file_is_value_error(push, tmp_path):
    (tmp_path / "push").write_text("x")
    with pytest.raises(ValueError):
        push.vapid_public_key()


def test_key_file_single_pem_block(push, tmp_path):
    from cryptography.hazmat.primitives import serialization
    from cryptography.hazmat.primitives.asymmetric import ec

    key = ec.generate_private_key(ec.SECP256R1())
    pem = key.private_bytes(
        serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8,
        serialization.NoEncryption())
    directory = tmp_path / "push"
    directory.mkdir()
    for content in (pem + b"junk\n", pem + pem,
                    b"junk\n" + pem):
        (directory / "vapid_private.pem").write_bytes(content)
        with pytest.raises(ValueError):
            push.vapid_public_key()
    (directory / "vapid_private.pem").write_bytes(pem)
    assert push.vapid_public_key()


def test_b64url_decode_canonical(push):
    assert push._b64url_decode("aGVsbG8") == b"hello"
    for bad in ("AA A", "AA*A", "A", "====", "", "aGVsbG8="):
        with pytest.raises(ValueError):
            push._b64url_decode(bad)
